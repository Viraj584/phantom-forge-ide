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
            "body_md": r"""### 1. Memory Model: Primitives Copy Values, Objects Copy References

JavaScript values split into **7 primitives** (`number`, `bigint`, `string`, `boolean`, `undefined`, `null`, `symbol`) and **objects** (`{}`, `[]`, `Map`, `Set`, `Date`, functions). A variable holding a primitive stores the value itself; a variable holding an object stores a **reference (pointer)** to the heap object.

```text
PRIMITIVES (value copy)                OBJECTS (reference copy)
let hp = 50;                           const a = { hp: 50 };
  hp ──► [ number: 50 ]                  a ──┐
let alt = hp;                                 ▼
  hp  ──► [ 50 ]                         [ heap: { hp: 50 } ]
  alt ──► [ 50 ]   (separate copy)       b = a  ──► same pointer!

hp = 100;                              a.hp = 100;
  hp  ──► [ 100 ]                        a ──┐
  alt ──► [ 50 ]   (unchanged)               ▼
                                         [ heap: { hp: 100 } ]  ◄── b sees 100 too!
```

```javascript
let hp = 50;
const alt = hp;          // copies the value
hp = 100;
console.log(alt, hp);    // Output: 50 100

const a = { hp: 50 };
const b = a;             // copies the REFERENCE
b.hp = 100;
console.log(a.hp, a === b); // Output: 100 true
```

Comparing objects with `===` asks **"same reference?"**, never **"same contents?"**:

```javascript
const x = { hp: 50 };
const y = { hp: 50 };
console.log(x === y);            // Output: false  (two separate heap objects)
console.log(x.hp === y.hp);      // Output: true   (primitive values compared)
```

Because objects are shared by reference, mutating a shared `config`, `state`, or `messages` array can leak changes into every caller. Use:

- **Spread `{ ...obj }` / `[...arr]`**: shallow copy (one level only).
- **`structuredClone(obj)`**: built-in deep clone (ES2022+) supporting nested objects, arrays, `Map`, `Set`, `Date`, `RegExp`, and cyclic graphs.
- **`JSON.parse(JSON.stringify(obj))`**: legacy deep clone that silently drops `undefined`, functions, `Symbol`, `Date` becomes a string, and cycles throw.

```javascript
const cfg = { retries: 0, nested: { mode: "fast" } };
const shallow = { ...cfg };
shallow.nested.mode = "slow";
console.log(cfg.nested.mode);    // Output: slow   (nested object was still shared!)

const deep = structuredClone(cfg);
deep.nested.mode = "turbo";
console.log(cfg.nested.mode, deep.nested.mode); // Output: slow turbo
```

### 2. Truthiness, `==` vs `===`, and the Nullish Coalescing Fix

Falsy values in JavaScript are exactly: `false`, `0`, `-0`, `0n`, `""`, `null`, `undefined`, and `NaN`. **Everything else is truthy** — including `"0"`, `"false"`, `[]`, and `{}`!

| Expression | Result | Why |
|---|---|---|
| `Boolean("")` | `false` | Empty string is falsy |
| `Boolean("0")` | `true` | Non-empty string is truthy! |
| `Boolean([])` | `true` | Every object is truthy |
| `Boolean({})` | `true` | Every object is truthy |
| `Boolean(0n)` | `false` | Zero BigInt is falsy |

**Always use `===` (strict equality)** and never `==` (loose equality), because `==` performs type coercion before comparing:

| Comparison | `==` | `===` |
|---|---|---|
| `""` vs `0` | `true` (string → 0) | `false` |
| `null` vs `undefined` | `true` | `false` |
| `[]` vs `false` | `true` (array → `""` → `0`) | `false` |
| `NaN` vs `NaN` | `false` | `false` (use `Number.isNaN` or `Object.is`) |
| `-0` vs `+0` | `true` | `true` (`Object.is(-0, 0)` is `false`) |

```javascript
console.log("" == 0, "" === 0);       // Output: true false
console.log(null == undefined);       // Output: true
console.log(null === undefined);      // Output: false
console.log([] == false, [] === false); // Output: true false
console.log(Number.isNaN(NaN), Object.is(NaN, NaN)); // Output: true true
console.log(Object.is(+0, -0));       // Output: false
```

> **Famous Trap + Official Fix**
> `0 || 10` returns `10` because `||` falls back on **any falsy value** — so valid `0`, `""`, and `false` are destroyed. `0 ?? 10` returns `0` because `??` (nullish coalescing, ES2020) falls back **only for `null` or `undefined`**.
> **Official Fix:** use `value ?? fallback` whenever `0`, `""`, or `false` are legitimate values (pagination `limit`, retry counts, feature flags, scores). Use `||` only when any falsy value should truly trigger the fallback.
> Remember: mixing `||` and `??` without parentheses (`a || b ?? c`) is a `SyntaxError`; write `(a || b) ?? c`.

```javascript
console.log(0 || 5, 0 ?? 5);          // Output: 5 0
console.log("" || "guest", "" ?? "guest"); // Output: guest ""
console.log(false || true, false ?? true); // Output: true false
console.log(null ?? "x", undefined ?? "y"); // Output: x y
```

### 3. Optional Chaining, Logical Assignment & the TDZ

Optional chaining `?.` short-circuits property access, bracket access, and function calls without throwing on `null` / `undefined`. It returns `undefined` for a missing link in the chain:

```javascript
const user = { profile: null };
console.log(user?.profile?.rank ?? 0);   // Output: 0
console.log(user.missing?.deep?.value);  // Output: undefined
const handlers = {};
console.log(handlers.onSave?.());        // Output: undefined  (does not call anything)
console.log(user.profile?.rank);         // Output: undefined
```

Logical assignment operators (ES2021) combine a check with a write: `a ??= b`, `a ||= b`, `a &&= b`.

```javascript
const opts = { retries: 0 };
opts.retries ??= 3;      // only writes if null/undefined, so stays 0
opts.timeout ??= 5000;   // missing -> becomes 5000
opts.verbose ||= true;   // false -> becomes true
opts.retries &&= 7;      // 0 is falsy -> remains 0
console.log(opts);       // Output: { retries: 0, timeout: 5000, verbose: true }
```

`const` freezes the **binding**, not the object. You cannot reassign `state = other`, but you can mutate `state.count` unless the object is frozen. `Object.freeze()` is **shallow** — nested objects remain mutable.

```javascript
const arr = [];
arr.push(1);                 // allowed: mutating the object, not the binding
console.log(arr);            // Output: [ 1 ]

const state = Object.freeze({ count: 0, nested: { hits: 0 } });
state.count = 99;            // silently ignored in sloppy mode, throws TypeError in strict mode
state.nested.hits = 5;       // still mutable (shallow freeze!)
console.log(state);          // Output: { count: 0, nested: { hits: 5 } }
```

`let` and `const` declarations are hoisted but stay in the **Temporal Dead Zone (TDZ)** from the start of the block until the declaration line executes; reading before it throws `ReferenceError`. `var` instead initializes to `undefined` and is function-scoped (more in Module 2).

```javascript
console.log(hoisted);        // Output: undefined
var hoisted = 1;

try {
  console.log(blocked);
} catch (err) {
  console.log(err.name);     // Output: ReferenceError
}
let blocked = 2;
```

> **Famous Trap + Official Fix**
> `typeof null === "object"` is a bug from JavaScript's 1995 first release (type tags) kept for backward compatibility. Never detect objects with `typeof x === "object"` alone; check `x !== null && typeof x === "object"`. And check `x === null || x === undefined` (or `x == null`) when you need to match both "missing" states.

### 4. Full-Stack / Frontend Connection: Immutable State Updates

React and most UI runtimes compare state by reference with `Object.is`. Mutating `state.nested.x` in place keeps the same reference, so React bails out and the screen goes stale; cloning creates a new top-level reference so the render runs.

```javascript
// React pattern: functional update + new object reference
const [profile, setProfile] = [ { name: "Alice", retries: 0 }, null ];

function update(retries) {
  setProfile(prev => prev ? { ...prev, retries } : prev); // new reference, 0 preserved
}
```

Real API payloads frequently omit nested fields. Optional chaining plus nullish coalescing prevents the classic `Cannot read properties of undefined` crash while preserving `0` counters:

```javascript
const api = { data: { user: { stats: { wins: 0 } } } };
const wins = api?.data?.user?.stats?.wins ?? 0;
const losses = api?.data?.user?.stats?.losses ?? 0;
console.log(`W/L: ${wins}/${losses}`);  // Output: W/L: 0/0
```

| Clone method | Depth | Preserves `Date`/`Map`/`Set` | Handles cycles | Drops |
|---|---|---|---|---|
| `{ ...obj }` / `Object.assign` | Shallow | Yes (same refs) | N/A | `undefined`? No, keeps own props |
| `structuredClone(obj)` | Deep | Yes | Yes | Functions, DOM nodes, `WeakMap`, symbols |
| `JSON.parse(JSON.stringify())` | Deep | No (`Date` → string) | Throws | `undefined`, functions, `Symbol`, `NaN` → `null` |

For React state, prefer **targeted spreads** (fast, explicit) and use `structuredClone` for deep independent snapshots such as undo stacks. Avoid `Object.freeze` only in production hot paths when profiling shows cost; in development it catches accidental mutation early.
""",
            "builtins": [
                {"name": "structuredClone(value)", "signature": "const copy = structuredClone(state);", "summary": "Built-in deep clone handling nested objects, arrays, Map, Set, Dates and cycles."},
                {"name": "?? (Nullish Coalescing)", "signature": "user?.profile?.rank ?? 0", "summary": "Falls back only on null/undefined, preserving 0, '' and false."},
                {"name": "?. (Optional Chaining)", "signature": "api?.data?.user?.name", "summary": "Short-circuits property access, bracket access and calls on null/undefined."},
                {"name": "=== / Object.is", "signature": "Object.is(a, b)", "summary": "Strict identity comparison; Object.is also treats NaN as equal to NaN and distinguishes -0 from +0."},
                {"name": "Object.freeze(obj)", "signature": "Object.freeze(cfg)", "summary": "Shallow-freezes an object's own properties against mutation."},
                {"name": "Object.isFrozen(obj)", "signature": "Object.isFrozen(obj)", "summary": "Checks whether an object has been frozen."},
                {"name": "Number.isNaN(x)", "signature": "Number.isNaN(x)", "summary": "Safe NaN check without coercing strings or objects."},
                {"name": "typeof x", "signature": "typeof x === \"object\" && x !== null", "summary": "Primitive type tag; remember typeof null is 'object'."}
            ],
            "starter": r"""const cfg = { retries: 0, nested: { mode: "fast" } };
const shallow = { ...cfg };
shallow.nested.mode = "slow";
console.log("Shallow shares nested:", cfg.nested.mode, "| copy:", shallow.nested.mode);

const clone = structuredClone(cfg);
clone.nested.mode = "turbo";
console.log("structuredClone stays isolated:", cfg.nested.mode, "| clone:", clone.nested.mode);

console.log("BUG with ||:", cfg.retries || 3, "| SAFE with ??:", cfg.retries ?? 3);
console.log("Optional chain:", cfg?.missing?.deep ?? "fallback");
console.log("Loose vs strict:", "" == 0, "" === 0, "| [] truthy:", Boolean([]));
console.log("Object refs:", { a: 1 } === { a: 1 }, cfg === cfg);
""",
            "quiz": [
                {
                    "id": "js-m01-q1", "kind": "predict",
                    "question": "What does `console.log(0 || 5, 0 ?? 5, null ?? 5)` print?",
                    "options": ["0 0 5", "5 0 5", "5 5 5", "0 5 5"],
                    "answer": 1,
                    "explanation": "`||` treats `0` as falsy and returns `5`; `??` only falls back for `null` or `undefined`, so `0 ?? 5` is `0` and `null ?? 5` is `5`."
                },
                {
                    "id": "js-m01-q2", "kind": "predict",
                    "question": "What does this snippet print?",
                    "code": "const a = { score: 10 };\nconst b = a;\nb.score += 5;\nconst c = { ...a };\nc.score = 99;\nconsole.log(a.score, c.score, a === b);",
                    "options": ["15 99 true", "10 99 false", "15 15 true", "10 99 true"],
                    "answer": 0,
                    "explanation": "`b = a` copies the reference so `a.score` becomes `15` and `a === b` is `true`. `{ ...a }` makes a new shallow object, so `c.score = 99` does not affect `a`."
                },
                {
                    "id": "js-m01-q3", "kind": "bug",
                    "question": "A settings screen calls `const limit = config.limit || 20;` and users report that setting the limit to `0` (meaning unlimited) is ignored. What is the official fix?",
                    "options": ["`const limit = config.limit && 20;`", "`const limit = config.limit ?? 20;`", "`const limit = Number(config.limit || 20);`", "`const limit = config.limit === 0 ? 0 : 0;`"],
                    "answer": 1,
                    "explanation": "`||` replaces every falsy value, including valid `0`. Nullish coalescing `??` only falls back when the value is `null` or `undefined`, so `0 ?? 20` stays `0`."
                },
                {
                    "id": "js-m01-q4", "kind": "concept",
                    "question": "Does `const state = { count: 1 };` make `state.count` immutable?",
                    "options": ["Yes, mutating `state.count` always throws TypeError", "No — `const` only prevents reassigning `state`; properties can still mutate unless the object is frozen", "Only in strict mode", "Only for arrays"],
                    "answer": 1,
                    "explanation": "`const` locks the variable binding to that reference, not the object's internal properties. Use `Object.freeze(state)` (shallow) to block property writes."
                },
                {
                    "id": "js-m01-q5", "kind": "concept",
                    "question": "Which statement about `JSON.parse(JSON.stringify(obj))` as a deep clone is TRUE?",
                    "options": ["It preserves `Date` objects as `Date` instances", "It drops `undefined`, functions, and `Symbol` values, turns `Date` into strings, and throws on circular references", "It is the only way to clone a `Map`", "It clones DOM nodes safely"],
                    "answer": 1,
                    "explanation": "JSON only has numbers, strings, booleans, null, arrays, and objects. Use `structuredClone` for Dates, Maps, Sets, and cyclic graphs."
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
            "body_md": r"""### 1. Lexical Scope & the Scope Chain

JavaScript uses **lexical (static) scope**: where a function is *written* in the source code decides which variables it can see, never where it is called from. Every function, block, and module creates an **Environment Record** linked to its parent environment.

```text
Source code                         Scope chain at runtime
global                              ┌─────────────────────────┐
  const app = "Phantom";            │ Global Env              │
  function outer() {                │   app: "Phantom"        │
    const level = 2;                │   outer: [Function]     │
    function inner() {              └──────────▲──────────────┘
      const msg = "hi";                         │ parent link
      return `${app}:${level}:${msg}`; ┌────────┴──────────────┐
    }                                   │ outer() Env           │
    return inner;                       │   level: 2            │
  }                                     │   inner: [Function]   │
                                        └──────────▲──────────────┘
                                                    │ parent link
                                        ┌───────────┴─────────────┐
                                        │ inner() Env             │
                                        │   msg: "hi"             │
                                        └─────────────────────────┘
```

The engine walks **up** the parent links to resolve identifiers. Inner scopes can shadow outer names; outer scopes can never see inner variables. Scope is determined at parse time, so `const fn = outer();` later called from a totally different module still resolves `app`, `level`, and `msg`.

```javascript
const app = "Phantom";
function outer() {
  const level = 2;
  function inner() {
    const msg = "hi";
    return `${app}:${level}:${msg}`;
  }
  return inner;
}
const fn = outer();
console.log(fn());  // Output: Phantom:2:hi
```

Block scope `{}` also applies to `let` and `const`:

```javascript
let x = 1;
{
  let x = 2;          // shadows outer x
  console.log(x);     // Output: 2
}
console.log(x);       // Output: 1
```

### 2. Closure Cells: Private State That Survives Return

A **closure** is a function plus the live environment it captured. When an inner function references an outer variable, the engine keeps that variable alive in a **closure cell** after the outer function returns. Every call to the outer function creates a fresh set of cells.

```text
const c = makeCounter(10);          const d = makeCounter(100);

c.next / c.peek                     d.next / d.peek
       │                                   │
       ▼                                   ▼
┌──────────────────────┐            ┌──────────────────────┐
│ Closure Env #1       │            │ Closure Env #2       │
│   n: 10 ─► 11 ─► 12  │            │   n: 100             │
└──────────────────────┘            └──────────────────────┘
        ▲                                   ▲
        └── completely independent cells ───┘
```

```javascript
function makeCounter(start = 0) {
  let n = start;                       // lives in a closure cell
  return {
    next: () => ++n,                   // reads & writes the cell
    peek: () => n,                     // reads the cell
  };
}

const c = makeCounter(10);
console.log(c.next(), c.next(), c.peek());  // Output: 11 12 12

const d = makeCounter(100);
console.log(c.peek(), d.peek());            // Output: 12 100  (separate cells!)
```

Because `n` is unreachable except through the returned closures, closures provide **true private state without classes**: no external code can assign `c.n = 999`.

```javascript
function createBank(initial) {
  let balance = initial;
  const history = [];
  return {
    deposit(amount) {
      balance += amount;
      history.push(+amount);
      return balance;
    },
    statement: () => history.map((a, i) => `#${i + 1}: +${a}`).join(", "),
  };
}
const bank = createBank(50);
console.log(bank.deposit(25), bank.deposit(5)); // Output: 75 80
console.log(bank.statement());                  // Output: #1: +25, #2: +5
console.log(bank.balance);                      // Output: undefined (not exposed)
```

### 3. `var` vs `let` in Loops, Currying & Higher-Order Helpers

`var` is **function-scoped** and hoisted as `undefined`; `let`/`const` are **block-scoped** with a fresh binding per loop iteration. That single difference explains the most famous closure interview bug:

```text
for (var i = 0; i < 3; i++) { fns.push(() => i); }
  ONE shared `i` cell:  [ i: 3 ] ◄── all three closures read it -> 3, 3, 3

for (let j = 0; j < 3; j++) { fns.push(() => j); }
  iteration 0: [ j: 0 ]   iteration 1: [ j: 1 ]   iteration 2: [ j: 2 ]
  three separate cells -> 0, 1, 2
```

```javascript
const bad = [];
for (var i = 0; i < 3; i++) bad.push(() => i);
console.log(bad.map(f => f()));          // Output: [ 3, 3, 3 ]

const good = [];
for (let j = 0; j < 3; j++) good.push(() => j);
console.log(good.map(f => f()));         // Output: [ 0, 1, 2 ]
```

> **Famous Trap + Official Fix**
> `for (var i = 0; i < 3; i++) setTimeout(() => console.log(i), 0);` logs `3 3 3`, not `0 1 2`, because every timer callback shares the same function-scoped `i`, which has already reached `3` when timers run. **Official Fix:** declare the loop variable with `let` so each iteration gets its own binding (`for (let i = 0; ...)`), or wrap the body in an IIFE that captures the current value.

**Higher-order functions** take or return functions. **Currying** turns `f(a, b, c)` into `f(a)(b)(c)`, enabling reusable partial applications:

```javascript
const add = a => b => c => a + b + c;
console.log(add(1)(2)(3));                 // Output: 6

const withPrefix = prefix => message => `[${prefix}] ${message}`;
const warn = withPrefix("WARN");
console.log(warn("disk low"));             // Output: [WARN] disk low
```

A memoized **Fibonacci** with a closure-held `Map` cache is another classic (note: naive recursion is exponential; caching makes it linear):

```javascript
function memoize(fn) {
  const cache = new Map();                 // private closure cell
  return function memoized(arg) {
    if (cache.has(arg)) return cache.get(arg);
    const result = fn.call(this, arg);
    cache.set(arg, result);
    return result;
  };
}

const slowSquare = n => { console.log("compute", n); return n * n; };
const fastSquare = memoize(slowSquare);
console.log(fastSquare(4), fastSquare(4), fastSquare(5));
// Output: compute 4
//         16 16 compute 5
//         25
```

`Function.prototype.bind` also produces a closure-like wrapper that permanently fixes `this` and optionally leading arguments (covered in depth in Module 3). A **`once`** helper uses a closure boolean to guard side effects such as one-time initialization:

```javascript
function once(fn) {
  let ran = false;
  let result;
  return (...args) => {
    if (!ran) {
      ran = true;
      result = fn(...args);
    }
    return result;
  };
}
const init = once(tag => `${tag} initialized`);
console.log(init("db"), init("other"));    // Output: db initialized db initialized
```

### 4. Full-Stack / Frontend Connection: Handlers, Memoization & Stale Closures

Every React function component is a closure over that render's props and state. Each render creates **new cells**, which is why an old callback still sees old values:

```javascript
function makeLogger(count) {
  return () => console.log("render saw count =", count);
}
const logFromFirstRender = makeLogger(0);
const logFromSecondRender = makeLogger(1);
logFromFirstRender();                      // Output: render saw count = 0
logFromSecondRender();                     // Output: render saw count = 1
```

> **Famous Trap + Official Fix**
> Calling `setCount(count + 1)` twice in one handler only increases count by 1 because both calls close over the same render's `count`. **Official Fix:** use a functional updater `setCount(c => c + 1)`, which reads the latest queued state, or mirror the value in a `useRef` when a timer/interval callback must see fresh values.

Debounce and throttle are closures in every frontend codebase: they capture a `timer` ID plus the latest arguments and cancel the previous timeout.

```javascript
function debounce(fn, ms) {
  let timer = null;                        // closure cell
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}
const search = debounce(q => console.log("fetch", q), 200);
search("rea");
search("react");   // only "react" fires after 200ms
```

On the backend (Node.js) the same mechanism powers request-scoped context, rate limiters, connection pools, and middleware factories. Leaking closures is also a real memory risk: an event listener or interval that keeps referencing a large object prevents garbage collection until you remove it, so always clean up timers/listeners in `useEffect` cleanup or `AbortSignal` handlers.

| Concept | `var` | `let` / `const` |
|---|---|---|
| Scope | Function | Block |
| Hoisting | Hoisted, initialized `undefined` | Hoisted, uninitialized (TDZ) |
| Redeclaration | Allowed in same function | SyntaxError |
| Loop closures | Share one binding | Fresh binding per iteration |
| Global object property | Yes (in scripts) | No |
""",
            "builtins": [
                {"name": "Function.prototype.bind", "signature": "fn.bind(ctx, arg1)", "summary": "Returns a new function with permanently bound this and optional partial arguments."},
                {"name": "Function.prototype.call / apply", "signature": "fn.call(ctx, a, b) / fn.apply(ctx, [a, b])", "summary": "Invokes immediately with an explicit this and positional or array arguments."},
                {"name": "Map", "signature": "const cache = new Map();", "summary": "Closure-held hash map for memoization with O(1) has/get/set."},
                {"name": "setTimeout / clearTimeout", "signature": "const id = setTimeout(fn, ms); clearTimeout(id);", "summary": "Timer APIs commonly wrapped by debounce/throttle closures."},
                {"name": "Global `let`/`const` block scope", "signature": "{ let tmp = 1; }", "summary": "Creates fresh per-block/per-iteration bindings that closures capture correctly."},
                {"name": "IIFE", "signature": "(() => { ... })()", "summary": "Immediately Invoked Function Expression creating a private scope (legacy module pattern)."},
                {"name": "queueMicrotask", "signature": "queueMicrotask(() => ...)", "summary": "Schedules a closure as a microtask after the current stack unwinds."}
            ],
            "starter": r"""function makeCounter(start = 0) {
  let n = start;
  return { next: () => ++n, peek: () => n };
}

const c = makeCounter(10);
const d = makeCounter(100);
console.log("c.next:", c.next(), c.next(), "| c.peek:", c.peek(), "| d.peek:", d.peek());

const bad = [];
for (var i = 0; i < 3; i++) bad.push(() => i);
const good = [];
for (let j = 0; j < 3; j++) good.push(() => j);
console.log("var loop closures:", bad.map(f => f()).join(","), "| let loop closures:", good.map(f => f()).join(","));

function once(fn) {
  let ran = false, result;
  return (...args) => {
    if (!ran) { ran = true; result = fn(...args); }
    return result;
  };
}
const init = once(tag => `${tag} initialized`);
console.log("once:", init("db"), "|", init("second-call"));

const add = a => b => c => a + b + c;
console.log("curried add(1)(2)(3):", add(1)(2)(3));

function memoize(fn) {
  const cache = new Map();
  return arg => cache.has(arg) ? cache.get(arg) : (cache.set(arg, fn(arg)), cache.get(arg));
}
const sq = memoize(n => n * n);
console.log("memoized:", sq(6), sq(6), "| then sq(7):", sq(7));
""",
            "quiz": [
                {
                    "id": "js-m02-q1", "kind": "predict",
                    "question": "What does `for (var i = 0; i < 3; i++) fns.push(() => i);` produce when calling all 3 functions afterwards?",
                    "options": ["0, 1, 2", "3, 3, 3", "undefined, undefined, undefined", "ReferenceError"],
                    "answer": 1,
                    "explanation": "`var` shares a single function-scoped binding across all loop iterations, and by call time it equals 3. Switching to `let` creates a fresh binding per iteration -> 0, 1, 2."
                },
                {
                    "id": "js-m02-q2", "kind": "predict",
                    "question": "What does this print?",
                    "code": "function outer() {\n  let n = 0;\n  return () => ++n;\n}\nconst a = outer();\nconst b = outer();\nconsole.log(a(), a(), b());",
                    "options": ["1 2 3", "1 2 1", "1 1 1", "0 0 0"],
                    "answer": 1,
                    "explanation": "Each call to `outer()` creates an independent closure environment with its own `n`. `a` increments twice to 2, while `b` starts fresh at 0 and returns 1."
                },
                {
                    "id": "js-m02-q3", "kind": "bug",
                    "question": "A button handler runs `setCount(count + 1)` and `setCount(count + 1)` back-to-back, but the display only increases by 1 per click. What is the fix?",
                    "options": ["Wrap both calls in `setTimeout`", "Use functional updates: `setCount(c => c + 1); setCount(c => c + 1);`", "Change `let count` to `var count`", "Call `count++` twice before the setters"],
                    "answer": 1,
                    "explanation": "Both calls close over the same render's `count`. Functional updaters receive the latest queued state, so each increments by 1 and the total grows by 2."
                },
                {
                    "id": "js-m02-q4", "kind": "concept",
                    "question": "How does a closure provide private state without ES classes?",
                    "options": ["By storing state on the global object", "Inner returned functions retain a live reference to outer function variables in a closure environment, and external code has no name to touch them", "By freezing every variable", "By using JSON serialization"],
                    "answer": 1,
                    "explanation": "The outer scope's bindings stay alive only through the returned functions; callers can invoke behavior but cannot directly access or reassign the captured variables."
                },
                {
                    "id": "js-m02-q5", "kind": "concept",
                    "question": "What is the Temporal Dead Zone (TDZ) for `let` and `const`?",
                    "options": ["A garbage collection pause", "The period from block entry until the declaration executes, during which accessing the binding throws `ReferenceError` instead of returning `undefined` like `var`", "A timeout error in browsers", "An async deadlock"],
                    "answer": 1,
                    "explanation": "`let`/`const` bindings are hoisted but uninitialized in their block until the declaration runs, so use-before-declaration fails fast with ReferenceError."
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
            "body_md": r"""### 1. The Prototype Chain: Delegation, Not Copying

Every object has an internal link to another object called its **prototype** (`[[Prototype]]`, accessible via `Object.getPrototypeOf`). When a property is read and not found on the object itself, the engine walks the prototype chain until it finds the property or reaches `null`.

```text
const dog = new Dog("Rex");

dog ───────────────► Dog.prototype ─────────► Object.prototype ─────► null
 │                   │ name: "Dog.prototype"  │ hasOwnProperty()     (end)
 │ own props:        │ speak()                │ toString()
 ├─ name: "Rex"      │ bark()
 │                   ▲
 └── [[Prototype]] ──┘

Lookup for dog.bark:
  1. own property on dog?        no
  2. property on Dog.prototype?  YES -> return function bark
  3. stop walking
```

Constructor functions link instances automatically through `new`: the instance gets `[[Prototype]] = Dog.prototype`, and `Dog.prototype.constructor === Dog`.

```javascript
function Animal(name) {
  this.name = name;
}
Animal.prototype.speak = function () {
  return `${this.name} makes a sound`;
};

function Dog(name) {
  Animal.call(this, name);
}
Dog.prototype = Object.create(Animal.prototype);
Dog.prototype.constructor = Dog;
Dog.prototype.bark = function () {
  return `${this.name} says woof`;
};

const rex = new Dog("Rex");
console.log(rex.bark());                        // Output: Rex says woof
console.log(rex.speak());                       // Output: Rex makes a sound
console.log(rex.hasOwnProperty("name"));        // Output: true
console.log(rex.hasOwnProperty("bark"));        // Output: false (inherited)
console.log(rex instanceof Dog, rex instanceof Animal); // Output: true true
```

**Own properties shadow prototype properties.** Assigning `rex.speak = ...` creates an own property; it never mutates `Dog.prototype`. Inherited methods are shared in memory across all instances, which is why adding a method to a prototype after creation makes it instantly available to existing instances.

```javascript
const base = { kind: "base", describe() { return `I am ${this.kind}`; } };
const child = Object.create(base);
child.kind = "child";                 // shadows base.kind
console.log(child.describe());        // Output: I am child
console.log(Object.getPrototypeOf(child) === base); // Output: true
console.log(base.isPrototypeOf(child));             // Output: true

const pure = Object.create(null);     // no prototype at all
console.log(typeof pure.toString);    // Output: undefined
```

> **Famous Trap + Official Fix**
> `Array.prototype` and `Object.prototype` are shared globally: adding `Array.prototype.last = ...` pollutes every array in the app and can break `for...in` loops or third-party libraries. **Official Fix:** never mutate built-in prototypes; write standalone utility functions or `static` class methods instead (and prefer `Object.hasOwn(obj, key)` over `obj.hasOwnProperty(key)`, which breaks on `Object.create(null)` objects and objects that define their own `hasOwnProperty`).

### 2. ES Classes Are Syntactic Sugar Over Prototypes

`class` is a cleaner syntax over the same prototype machinery. Methods live on `Class.prototype` (non-enumerable), constructor logic runs on `new`, `static` members live on the class itself, `extends` wires the prototype chain, and `super` calls the parent constructor or method.

```text
class Timer
  Timer.prototype          ──► tick, get ticks (shared, non-enumerable)
  Timer (constructor)      ──► static create, static kind
  timer instance           ──► own fields: label, #ticks (private slot)

timer.tick()  ──► found on Timer.prototype via [[Prototype]]
Timer.create() ──► found on constructor `Timer` itself
```

```javascript
class Shape {
  #secret = "shape-private";
  static kind = "geometry";
  constructor(name) { this.name = name; }
  area() { return 0; }
  describe() { return `${this.name}: area=${this.area()}`; }
  reveal() { return this.#secret; }
}

class Square extends Shape {
  #side;
  constructor(side) {
    super("square");
    this.#side = side;
  }
  area() { return this.#side ** 2; }       // overrides Shape#area
  get side() { return this.#side; }
  set side(v) {
    if (v <= 0) throw new RangeError("side must be positive");
    this.#side = v;
  }
}

const sq = new Square(4);
console.log(sq.describe());               // Output: square: area=16
console.log(Square.kind, sq.reveal());    // Output: geometry shape-private
sq.side = 5;
console.log(sq.area());                   // Output: 25
console.log(Object.keys(sq));             // Output: [ 'name' ]  (#side is not enumerable)
console.log(sq.side);                     // Output: 5 (getter on prototype)
```

`#private` fields are enforced by the JavaScript engine: reading `sq.#side` outside the class body is a **syntax error**, and `Object.keys`, `JSON.stringify`, and `for...in` never expose them. This is real encapsulation, unlike the `_underscore` naming convention.

```javascript
class Vault {
  #code = 1234;
  check(input) { return input === this.#code; }
}
const v = new Vault();
console.log(v.check(1234), v.check(9999)); // Output: true false
console.log(Object.keys(v));               // Output: []
// v.#code;  // SyntaxError: Private field '#code' must be declared in an enclosing class
```

Note that **class fields declared as arrow functions** (`tick = () => ...`) are created as **own properties on every instance**, not on the prototype. That costs a little memory per instance but permanently binds `this`, which is gold for callbacks.

| Feature | Prototype method | Arrow class field |
|---|---|---|
| Stored on | `Class.prototype` (shared) | Each instance (own property) |
| `this` inside | Dynamic (call-site) | Lexical (always the instance) |
| Detached callback safe? | No — needs `.bind` | Yes |
| Memory per instance | 0 extra | One function object |
| `super` usable? | Yes | Yes (lexical) |

### 3. `this` Binding: Call-Site Rules & Arrow Functions

`this` is **not** "the function itself" and is **not** lexical except in arrow functions. For regular functions it is decided by *how the function is called*:

| Call form | `this` value |
|---|---|
| `obj.method()` | `obj` (the receiver before the dot) |
| `fn()` in strict mode / ESM | `undefined` |
| `fn()` in sloppy mode | `globalThis` |
| `fn.call(a, ...)` / `fn.apply(a, [...])` | `a` |
| `new Fn()` | the freshly created instance |
| Arrow function `() => this` | inherited from enclosing lexical scope (ignores `.call`/`.bind`) |

```javascript
"use strict";
const user = {
  name: "Ada",
  greet() { return `Hello ${this.name}`; },
  arrowGreet: () => `Hello ${this?.name}`,
};

console.log(user.greet());                // Output: Hello Ada
const detached = user.greet;
try {
  detached();                             // `this` is undefined
} catch (err) {
  console.log(err.name);                  // Output: TypeError
}
console.log(detached.call(user));         // Output: Hello Ada
console.log(detached.bind(user)());       // Output: Hello Ada
```

> **Famous Trap + Official Fix**
> Passing a method as a callback — `setTimeout(obj.method, 0)` or `button.addEventListener("click", this.handleClick)` — **detaches** it from its receiver, so `this` becomes `undefined` in strict/ESM code and throws `Cannot read properties of undefined`. **Official Fix:** either bind in the constructor (`this.handleClick = this.handleClick.bind(this)`), define the handler as an arrow class field (`handleClick = () => { ... }`), or pass a wrapper (`setTimeout(() => obj.method(), 0)`).

Arrow functions capture `this` from where they are **defined**, so `.call`, `.apply`, and `.bind` cannot change it. That makes them perfect for `map`, timers inside methods, and nested callbacks, and terrible for object methods that need the object as `this`.

```javascript
const counter = {
  count: 0,
  start() {
    setTimeout(() => {               // arrow captures start()'s this = counter
      this.count++;
      console.log("tick", this.count);
    }, 0);
  },
};
counter.start();                         // Output: tick 1

const host = {
  value: 7,
  make() { return () => this.value; },        // arrow captures make()'s this
};
console.log(host.make()());                    // Output: 7
const captured = host.make();
console.log(captured(), captured.call({ value: 123 })); // Output: 7 7  (arrow ignores call's thisArg)
```

`new` binding also overrides `this` even on a bound function, and explicit `.call`/`.bind` on a normal function wins over the implicit global default. Constructor functions should be called only with `new`; ES classes enforce this and throw `TypeError: Class constructor cannot be invoked without 'new'`.

### 4. Full-Stack / Frontend Connection: Classes, Events & Custom Errors

Frontend frameworks constantly attach methods as callbacks. A React class component or a custom Web Component must bind event handlers or use arrow fields; otherwise clicking a button calls the method with `this = undefined` (or the DOM element that fired the event!). That last part is a classic trap: a non-bound handler passed to `addEventListener` gets `this === element`, not your component.

```javascript
class Toggle {
  #open = false;
  constructor(label) {
    this.label = label;
    this.onClick = this.onClick.bind(this);   // explicit fix
  }
  onClick() {
    this.#open = !this.#open;
    return `${this.label}: ${this.#open ? "OPEN" : "CLOSED"}`;
  }
}
const t = new Toggle("menu");
const handler = t.onClick;
console.log(handler(), handler());            // Output: menu: OPEN
                                              //         menu: CLOSED
```

Custom error classes rely on `extends Error`, setting `this.name`, and restoring the prototype (modern engines handle `new.target` correctly, but `instanceof` checks still matter when transpiling):

```javascript
class HttpError extends Error {
  constructor(status, message, options) {
    super(message, options);
    this.name = "HttpError";
    this.status = status;
  }
  get isClientError() { return this.status >= 400 && this.status < 500; }
}
const err = new HttpError(404, "Not found");
console.log(err instanceof HttpError, err instanceof Error); // Output: true true
console.log(err.name, err.status, err.message);              // Output: HttpError 404 Not found
```

The prototype chain also explains `instanceof` across module boundaries: two copies of a class (e.g., duplicated npm packages or iframes) have different `.prototype` objects, so `err instanceof HttpError` can be `false` even when `err.name === "HttpError"`. Prefer brand checks (`static isHttpError(v) { return v instanceof HttpError; }`) or tagged fields in those cases, and use `#private` fields for state that must never leak into serialized JSON or React props.
""",
            "builtins": [
                {"name": "Object.getPrototypeOf / setPrototypeOf", "signature": "Object.getPrototypeOf(obj)", "summary": "Inspects or sets an object's [[Prototype]] link."},
                {"name": "Object.create(proto)", "signature": "const o = Object.create(null);", "summary": "Creates an object with an explicit prototype (or none)."},
                {"name": "Object.hasOwn(obj, key)", "signature": "Object.hasOwn(obj, \"name\")", "summary": "Safe own-property check that works on null-prototype objects."},
                {"name": "Function.prototype.call / apply / bind", "signature": "fn.call(target, a, b)", "summary": "Explicitly sets this for invocation or creates a permanently bound wrapper."},
                {"name": "instanceof", "signature": "err instanceof Error", "summary": "Walks the prototype chain to test whether an object inherits from a constructor."},
                {"name": "class / extends / super", "signature": "class Square extends Shape { constructor(s) { super(\"square\"); } }", "summary": "Prototype-based class syntax with inheritance and parent dispatch."},
                {"name": "#private class fields", "signature": "class Vault { #code = 1234; }", "summary": "Engine-enforced private fields inaccessible and invisible outside the class body."},
                {"name": "static class members", "signature": "static kind = \"geometry\";", "summary": "Properties and methods stored on the constructor itself, not instances."}
            ],
            "starter": r"""class Timer {
  #ticks = 0;
  static created = 0;
  constructor(label) {
    this.label = label;
    Timer.created++;
  }
  // Arrow field binds `this` lexically so passing it as a callback NEVER loses `this`.
  tick = () => { this.#ticks++; return `${this.label}:${this.#ticks}`; };
  get ticks() { return this.#ticks; }
}

const t = new Timer("sprint");
const detached = t.tick;
console.log("detached arrow callback:", detached(), detached());
console.log("private getter:", t.ticks, "| instances:", Timer.created);

class Animal {
  constructor(name) { this.name = name; }
  speak() { return `${this.name} makes a sound`; }
}
class Dog extends Animal {
  speak() { return `${super.speak()} -> woof`; }
}
const rex = new Dog("Rex");
console.log("prototype chain:", rex.speak());
console.log("instanceof:", rex instanceof Dog, rex instanceof Animal, "| own bark:", Object.hasOwn(rex, "speak"));

const obj = { name: "Ada", greet() { return `Hello ${this.name}`; } };
const loose = obj.greet;
console.log("bound recovers this:", loose.call(obj), "| arrow keeps this:", detached());
""",
            "quiz": [
                {
                    "id": "js-m03-q1", "kind": "bug",
                    "question": "Why does `const f = obj.method; f();` throw `TypeError: Cannot read properties of undefined` in strict/ESM code?",
                    "options": ["Methods are deleted when copied", "Detaching a regular method loses its call-site `this`, which becomes `undefined` in strict mode", "Strict mode forbids storing functions in variables", "The prototype chain breaks"],
                    "answer": 1,
                    "explanation": "Regular functions bind `this` at call time (`obj.method()` -> obj; bare `f()` -> undefined in strict mode). Use `.bind(obj)`, a wrapper arrow, or an arrow class field."
                },
                {
                    "id": "js-m03-q2", "kind": "predict",
                    "question": "What does this print?",
                    "code": "const obj = {\n  name: \"owl\",\n  arrow: () => this.name,\n  regular() { return this.name; }\n};\nconsole.log(obj.regular(), obj.arrow.call({ name: \"cat\" }));",
                    "options": ["owl cat", "owl undefined", "undefined undefined", "cat owl"],
                    "answer": 1,
                    "explanation": "`obj.regular()` gets `this = obj` -> `\"owl\"`. The arrow function captures lexical `this` from the module scope (where `this.name` is undefined) and ignores `.call({ name: \"cat\" })`."
                },
                {
                    "id": "js-m03-q3", "kind": "concept",
                    "question": "Can you rebind an arrow function's `this` using `.call(otherObj)`?",
                    "options": ["Yes, always", "No — arrow functions permanently capture lexical `this` from where they were defined and ignore `.call`/`.apply`/`.bind`", "Only in Node.js", "Only if declared with `var`"],
                    "answer": 1,
                    "explanation": "Arrow functions have no own `this` binding; `.call`, `.apply`, and `.bind` pass arguments but cannot override the captured lexical `this`."
                },
                {
                    "id": "js-m03-q4", "kind": "concept",
                    "question": "What does `#count = 0` inside a JavaScript `class` declare?",
                    "options": ["A comment", "A runtime-enforced private field that is inaccessible and non-enumerable outside the class body", "A static constant", "A TypeScript-only decorator"],
                    "answer": 1,
                    "explanation": "Private fields are checked by the JS engine; external access is a SyntaxError and reflection APIs like Object.keys or JSON.stringify do not expose them."
                },
                {
                    "id": "js-m03-q5", "kind": "predict",
                    "question": "Where does the method `speak` live on this instance, and what does `Object.hasOwn(rex, \"speak\")` return?",
                    "code": "class Dog { speak() { return \"woof\"; } }\nconst rex = new Dog();",
                    "options": ["Own property on `rex`; returns `true`", "On `Dog.prototype` (inherited); returns `false`", "On `Object.prototype`; returns `false`", "On `Dog` constructor; returns `false`"],
                    "answer": 1,
                    "explanation": "Class methods are defined on `Dog.prototype` and shared by all instances, so `rex` inherits `speak` and does not own it."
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
            "summary": "`Map`/`Set` vs plain Objects, `Object.groupBy`, `toSorted`/`toReversed`, and `map`/`filter`/`reduce` pipelines.",
            "body_md": r"""### 1. Mental Model: `Map`/`Set` Beat Plain `{}` for Dynamic Keys

A plain object `{}` is a record whose keys are **always coerced to strings or symbols**: `obj[1]` and `obj["1"]` are the same property, and `obj[{ id: 1 }]` uses the string `"[object Object]"`! Objects also inherit `Object.prototype` keys (`toString`, `constructor`, `__proto__`), which can collide with user data.

**`Map`** stores true key-value pairs with **any key type** (objects, functions, numbers, `NaN`, `null`), keeps **insertion order**, exposes `.size`, and iterates directly. **`Set`** stores unique values using the same equality rules (SameValueZero, so `NaN` equals `NaN` and `0` equals `-0`).

```text
Plain Object {}                     Map
obj[1] = "a";                       m.set(1, "a");
obj["1"] = "b";  // overwrites!      m.set("1", "b");  // DIFFERENT keys!
obj[{x:1}] = "c";                   m.set({x:1}, "c"); // key = that object
key stored: "[object Object]"        keys: 1, "1", {x:1}

obj.__proto__ -> Object.prototype   m.__proto__ -> Map.prototype (no data)
keys count: Object.keys(obj).length m.size  (O(1))
```

```javascript
const obj = {};
obj[1] = "number-one";
obj["1"] = "string-one";              // same key as 1 -> overwrites!
obj[{ id: 1 }] = "object-key";        // coerced to "[object Object]"
console.log(obj);                     // Output: { '1': 'string-one', '[object Object]': 'object-key' }

const m = new Map();
m.set(1, "number-one");
m.set("1", "string-one");
const keyObj = { id: 1 };
m.set(keyObj, "object-key");
console.log(m.get(1), m.get("1"), m.get(keyObj)); // Output: number-one string-one object-key
console.log(m.size, [...m.keys()].length);         // Output: 3 3
```

**`Set`** deduplicates in O(1) per insert and preserves first-seen order — far faster than `arr.filter((x, i) => arr.indexOf(x) === i)` on large arrays:

```javascript
const tags = new Set(["js", "rust", "js", "js", "c"]);
tags.add("rust");
console.log(tags.size, [...tags]);    // Output: 3 [ 'js', 'rust', 'c' ]
console.log(tags.has("js"), tags.has("go")); // Output: true false
tags.delete("rust");
console.log([...tags]);               // Output: [ 'js', 'c' ]
```

**`WeakMap` / `WeakSet`** hold their object keys **weakly**: when nothing else references a key object, garbage collection frees both the key and its entry. They are not iterable and have no `.size`, which is exactly why they are leak-proof for attaching metadata to DOM nodes, React fibers, or cached objects.

```javascript
const metadata = new WeakMap();
function attach(el) {
  metadata.set(el, { clicks: 0 });
  return el;
}
const node = attach({ id: "save-btn" });
metadata.get(node).clicks++;
console.log(metadata.get(node));      // Output: { clicks: 1 }
// node = null;  -> later GC automatically drops the entry
```

> **Famous Trap + Official Fix**
> Using an object as a plain-object key (`counts[user] = 1`) turns every user into the string `"[object Object]"`, merging all their counts into one bucket; and looking up a missing key on `{}` can hit inherited methods like `toString` or `__proto__`. **Official Fix:** use `Map` when keys are dynamic, non-string, or user-controlled (`counts.get(user) ?? 0`), and use `Object.create(null)` or `Map` for dictionary maps. Even on plain objects, use `Object.hasOwn(obj, key)` before trusting a lookup, and `Object.fromEntries(map)` to convert a `Map` back to a plain object for `JSON.stringify`.

### 2. Destructuring, Spread & Rest in Practice

Destructuring unpacks arrays/iterables by position and objects by key, using the **same property lookup** (`[[Get]]`). Defaults apply only when the extracted value is `undefined` — not `null`, `0`, or `""`.

```javascript
const [first, second = "fallback", ...rest] = [10, undefined, 30, 40];
console.log(first, second, rest);     // Output: 10 fallback [ 30, 40 ]

const { name: userName, role = "viewer", ...flags } = { name: "Ada", admin: true };
console.log(userName, role, flags);   // Output: Ada viewer { admin: true }

let a = 1, b = 2;
[a, b] = [b, a];                      // classic swap without temp variable
console.log(a, b);                    // Output: 2 1
```

Nested destructuring and function parameter destructuring make React props and API payloads readable:

```javascript
function renderCard({ title, meta: { views = 0, likes = 0 } = {}, tags = [] }) {
  return `${title} | views=${views} likes=${likes} tags=${tags.join(",")}`;
}
console.log(renderCard({ title: "Signals", meta: { views: 5 } }));
// Output: Signals | views=5 likes=0 tags=
console.log(renderCard({ title: "Draft" }));
// Output: Draft | views=0 likes=0 tags=
```

`...` is **context-dependent**:
- In a **spread** position (`[...arr]`, `{ ...obj }`, `fn(...args)`), it copies/expands elements into a new array/object or call arguments (shallow!).
- In a **rest** position (`const [a, ...rest]`, `function f(a, ...rest)`), it collects remaining items into a fresh array/object.
- For function calls, `fn(...args)` passes arguments positionally; object spread copies own enumerable properties only (not prototype methods, not non-enumerable fields, not private fields).

```javascript
const base = { theme: "dark", fontSize: 14 };
const overrides = { fontSize: 18 };
const merged = { ...base, ...overrides, debug: true };
console.log(merged);                  // Output: { theme: 'dark', fontSize: 18, debug: true }
// base is NOT mutated:
console.log(base.fontSize);           // Output: 14

const nums = [3, 1, 2];
console.log(Math.max(...nums), [...nums, 4]); // Output: 3 [ 3, 1, 2, 4 ]
```

> **Famous Trap + Official Fix**
> `const { profile: { name } } = user;` throws `TypeError: Cannot destructure property 'name' of 'undefined'` when `user.profile` is missing, and `const { a = 5 } = { a: null }` keeps `a = null` (defaults do NOT handle `null`). **Official Fix:** provide a fallback for every optional branch (`const { profile: { name } = {} } = user ?? {};`) and normalize nullish values explicitly with `??` when `null` should map to a default (`const a = raw.a ?? 5;`). Never destructure a possibly null/undefined parameter without a default or guard.

### 3. Array Pipelines: `map`, `filter`, `reduce` & Friends

Array higher-order methods let you express transformations as **pipelines** instead of manual index loops. Each step returns a new value (except mutating methods like `sort`, `splice`, `push`, `reverse`), so chaining is safe and composable.

| Method | Callback signature | Returns | Mutates original? |
|---|---|---|---|
| `map(fn)` | `(value, index, array)` | New array of same length | No |
| `filter(fn)` | `(value, index, array)` | New array with truthy predicate items | No |
| `reduce(fn, init)` | `(acc, value, index, array)` | Single accumulated value | No |
| `flatMap(fn)` | `(value, index, array)` | New array flattened one level | No |
| `find` / `findLast` | `(value, index, array)` | First/last matching item or `undefined` | No |
| `some` / `every` | `(value, index, array)` | Boolean (short-circuits) | No |
| `forEach(fn)` | `(value, index, array)` | `undefined` (cannot break or return result) | No |
| `sort(cmp)` / `reverse()` | optional comparator | Same array reference | **Yes** |

```javascript
const orders = [
  { id: 1, total: 120, status: "paid" },
  { id: 2, total: 80, status: "refunded" },
  { id: 3, total: 250, status: "paid" },
];

const paidTotal = orders
  .filter(o => o.status === "paid")       // keep only paid
  .map(o => o.total)                      // extract totals
  .reduce((sum, n) => sum + n, 0);        // sum with initial value
console.log(paidTotal);                   // Output: 370

const words = ["hello", "phantom", "ide"];
console.log(words.flatMap(w => w.split("e"))); // Output: [ 'h', 'llo', 'phantom', 'id', '' ]
console.log(words.find(w => w.length > 6));    // Output: phantom
console.log(orders.some(o => o.total > 200), orders.every(o => o.total > 50)); // Output: true true
```

`reduce` is the universal folder. Always pass an **initial value** so empty arrays return the right identity (`0`, `""`, `[]`, `{}`) instead of throwing `TypeError: Reduce of empty array with no initial value`:

```javascript
const cart = [
  { sku: "book", qty: 2, price: 15 },
  { sku: "pen", qty: 3, price: 4 },
  { sku: "book", qty: 1, price: 15 },
];

const bySku = cart.reduce((acc, item) => {
  const entry = acc.get(item.sku) ?? { qty: 0, cents: 0 };
  entry.qty += item.qty;
  entry.cents += item.qty * item.price * 100;
  acc.set(item.sku, entry);
  return acc;
}, new Map());

console.log(bySku.get("book"));   // Output: { qty: 3, cents: 4500 }
console.log(bySku.get("pen"));    // Output: { qty: 3, cents: 1200 }
```

**Rules of thumb:**
- Use `map` when output length equals input length; `filter` to remove; `reduce` to collapse to one thing; `for...of` when you need early `break`/`continue` or `await` sequentially.
- Do not mutate the accumulator inside `map`/`filter` callbacks; each callback should be pure and return a value.
- Chaining creates one intermediate array per step. For huge arrays (millions of rows) a single `for...of` loop avoids allocations; for UI-sized data readability wins.

> **Famous Trap + Official Fix**
> `[10, 2, 30, 1].sort()` returns `[1, 10, 2, 30]`, not `[1, 2, 10, 30]`, because `.sort()` without a comparator converts every element to a **UTF-16 string** and sorts lexicographically (`"10" < "2"`). **Official Fix:** pass a comparator for every non-string sort: `nums.sort((a, b) => a - b)` ascending or `(a, b) => b - a` descending. In React/Redux state, also use non-mutating `nums.toSorted((a, b) => a - b)` (ES2023) so the original array reference is untouched and renders still trigger.

### 4. ES2023–ES2024 Immutable Array APIs, `Object.groupBy` & Full-Stack Connection

Modern JavaScript added copy-on-write array methods that never mutate the receiver. They are tailor-made for React state, Redux reducers, and undo stacks:

| API (ES2023/ES2024) | Example | Result | Original array |
|---|---|---|---|
| `toSorted(cmp)` | `[3,1,2].toSorted((a,b)=>a-b)` | `[1,2,3]` | unchanged |
| `toReversed()` | `[1,2,3].toReversed()` | `[3,2,1]` | unchanged |
| `toSpliced(start, del, ...items)` | `[1,2,3].toSpliced(1,1,"x")` | `[1,"x",3]` | unchanged |
| `with(index, value)` | `[1,2,3].with(-1, 9)` | `[1,2,9]` | unchanged |
| `at(index)` | `[10,20,30].at(-1)` | `30` | n/a |
| `Object.groupBy(items, fn)` | groups callback return keys | object of arrays | n/a |
| `Map.groupBy(items, fn)` | groups any key type | `Map` of arrays | n/a |

```javascript
const scores = [42, 91, 75, 60, 88];
console.log(scores.toSorted((a, b) => a - b)); // Output: [ 42, 60, 75, 88, 91 ]
console.log(scores.toReversed());              // Output: [ 88, 60, 75, 91, 42 ]
console.log(scores.with(0, 100));              // Output: [ 100, 91, 75, 60, 88 ]
console.log(scores);                           // Output: [ 42, 91, 75, 60, 88 ]

const students = [
  { name: "Ada", grade: 92 },
  { name: "Lin", grade: 78 },
  { name: "Kim", grade: 95 },
  { name: "Noah", grade: 64 },
];
const bands = Object.groupBy(students, s => (s.grade >= 90 ? "A" : s.grade >= 70 ? "B" : "C"));
console.log(JSON.stringify(bands));
// Output: {"A":[{"name":"Ada","grade":92},{"name":"Kim","grade":95}],"B":[{"name":"Lin","grade":78}],"C":[{"name":"Noah","grade":64}]}

const byBand = Map.groupBy(students, s => (s.grade >= 90 ? "A" : "B"));
console.log(byBand.get("A").length, byBand.get("B").length); // Output: 2 2
```

Note: `Object.groupBy` returns a **null-prototype object**, which is great (no prototype pollution) but means calling `.hasOwnProperty()` on it throws — use `Object.hasOwn(bands, "A")` or spread into a regular object before JSON serialization. `Map.groupBy` supports object keys and always returns a `Map`.

**Full-Stack / Frontend Connection:** UI state should be treated as immutable snapshots. A React reducer updating a row should use `items.with(index, next)` or `items.map(...)`, sorting should use `.toSorted(...)`, and list deletion should use `.toSpliced` or `.filter`. Using `.sort()`/`.splice()` in place mutates the previous state object, breaks memoized selectors (`useMemo` deps compare references), and makes time-travel debugging lie. On the backend, `Map`/`Set` replace object hash maps for request caches, rate-limit buckets, and deduplicating WebSocket rooms; `WeakMap` attaches per-connection metadata without leaks; `Object.groupBy`/`Map.groupBy` power grouped API responses and database join hydration in one pass. Remember that `JSON.stringify` serializes a `Map` as `{}` — convert with `Object.fromEntries(map)` first, or send an array of entries when keys are not strings.

```javascript
// Tiny URL shortener counter using Map + pipeline
const clicks = ["docs", "pricing", "docs", "blog", "docs", "pricing"];
const totals = clicks.reduce((map, slug) => map.set(slug, (map.get(slug) ?? 0) + 1), new Map());
const leaderboard = [...totals]
  .toSorted(([, a], [, b]) => b - a)
  .map(([slug, count]) => `${slug}:${count}`);
console.log(leaderboard.join(", "));   // Output: docs:3, pricing:2, blog:1
```
""",
            "builtins": [
                {"name": "Map / WeakMap", "signature": "const m = new Map(); m.set(key, value);", "summary": "True O(1) key-value map accepting any key type; WeakMap keys are weakly referenced and garbage-collected."},
                {"name": "Set / WeakSet", "signature": "const s = new Set(arr); s.has(x);", "summary": "O(1) uniqueness collection preserving insertion order; WeakSet holds objects weakly."},
                {"name": "Array.prototype.toSorted / toReversed / toSpliced / with", "signature": "nums.toSorted((a, b) => a - b)", "summary": "ES2023 copy-on-write array methods that return a modified copy without mutating the original."},
                {"name": "Array.prototype.at", "signature": "arr.at(-1)", "summary": "Reads an element by positive or negative index; negative counts from the end."},
                {"name": "Object.groupBy / Map.groupBy", "signature": "Object.groupBy(items, item => key)", "summary": "ES2024 one-pass grouping into arrays keyed by callback result (object or Map)."},
                {"name": "Object.fromEntries / entries", "signature": "Object.fromEntries(map)", "summary": "Converts between entry lists, Maps, and plain objects."},
                {"name": "Array.prototype.flatMap / findLast / some / every", "signature": "arr.flatMap(x => [x, x * 2])", "summary": "Pipeline array helpers for mapping+flattening, reverse search and boolean tests with short-circuiting."},
                {"name": "Array.prototype.reduce", "signature": "arr.reduce((acc, x) => acc + x, 0)", "summary": "Folds an array into any accumulator; always pass an initial value."}
            ],
            "starter": r"""const nums = [10, 2, 30, 1];
console.log("TRAP default sort (mutates copy):", [...nums].sort());
console.log("SAFE numeric toSorted:", nums.toSorted((a, b) => a - b));
console.log("Original untouched:", nums);

const hits = new Map();
for (const tag of ["rust", "js", "rust", "c", "js", "rust"]) {
  hits.set(tag, (hits.get(tag) ?? 0) + 1);
}
console.log("Map counts:", Object.fromEntries(hits), "| size:", hits.size);

const unique = new Set(["js", "c", "js", "rust"]);
console.log("Set dedupe:", [...unique], "| has rust:", unique.has("rust"));

const orders = [
  { id: 1, total: 120, status: "paid" },
  { id: 2, total: 80, status: "refunded" },
  { id: 3, total: 250, status: "paid" },
];
const paidTotal = orders.filter(o => o.status === "paid").map(o => o.total).reduce((a, b) => a + b, 0);
console.log("Pipeline paid total:", paidTotal);

const { name: hero = "Dante", ...flags } = { admin: true, level: 99 };
console.log("Destructured:", hero, flags);

const grouped = { ...Object.groupBy(orders, o => o.status) };
console.log("Grouped keys:", Object.keys(grouped), "| paid count:", grouped.paid.length);

const copy = nums.with(1, 99);
console.log("with(-):", copy, "| original still:", nums);
""",
            "quiz": [
                {
                    "id": "js-m04-q1", "kind": "predict",
                    "question": "What does `[10, 2, 30, 1].sort()` return in JavaScript?",
                    "options": ["[1, 2, 10, 30]", "[1, 10, 2, 30] because the default `.sort()` compares UTF-16 string conversions", "[30, 10, 2, 1]", "TypeError: sort requires a comparator"],
                    "answer": 1,
                    "explanation": "Without a comparator, `.sort()` converts items to strings and compares UTF-16 code units: ['10','2','30','1'] sorts to ['1','10','2','30'], giving [1, 10, 2, 30]. Always pass `(a, b) => a - b` for numeric sorts."
                },
                {
                    "id": "js-m04-q2", "kind": "predict",
                    "question": "What does this code print?",
                    "code": "const m = new Map();\nm.set(1, \"a\").set(\"1\", \"b\");\nconst o = {};\no[1] = \"a\"; o[\"1\"] = \"b\";\nconsole.log(m.size, Object.keys(o).length, m.get(1), o[1]);",
                    "options": ["1 1 a a", "2 1 a b", "2 2 a b", "1 2 b a"],
                    "answer": 1,
                    "explanation": "`Map` keeps numeric `1` and string `\"1\"` as distinct keys (`size` 2, `m.get(1)` is `\"a\"`). Plain-object keys are coerced to strings, so both assignments hit key `\"1\"`, leaving one key with value `\"b\"`."
                },
                {
                    "id": "js-m04-q3", "kind": "bug",
                    "question": "In a React reducer, `state.items.sort((a, b) => a.rank - b.rank); return { ...state };` fails to re-render the list. What is the official fix?",
                    "options": ["Wrap the sort in `setTimeout`", "Use `const items = state.items.toSorted((a, b) => a.rank - b.rank); return { ...state, items };`", "Remove the comparator", "Use `JSON.stringify(state)`"],
                    "answer": 1,
                    "explanation": "`.sort()` mutates the existing array in place, so the previous and next state still share the same array reference. `.toSorted()` returns a new sorted array, creating a new reference that React detects."
                },
                {
                    "id": "js-m04-q4", "kind": "concept",
                    "question": "What special property does `WeakMap` have for caching metadata attached to DOM nodes or objects?",
                    "options": ["It persists to localStorage", "Keys are held weakly, so when a key object is otherwise unreachable, garbage collection automatically frees its entry", "It supports only string keys", "It keeps keys sorted"],
                    "answer": 1,
                    "explanation": "`WeakMap` prevents memory leaks when associating auxiliary data with transient objects; it is not iterable and has no `size`, by design."
                },
                {
                    "id": "js-m04-q5", "kind": "concept",
                    "question": "Which statement about `Object.groupBy(items, fn)` is TRUE?",
                    "options": ["It returns an array of groups in order", "It returns a null-prototype object whose keys are callback return values mapped to arrays of matching items", "It mutates the input arrays by sorting them", "It only accepts string predicates returning booleans"],
                    "answer": 1,
                    "explanation": "ES2024 `Object.groupBy` returns a null-prototype object of arrays; use `Object.hasOwn` or spread it, and `Map.groupBy` when keys are objects or non-strings."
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
            "body_md": r"""### 1. The Iteration Protocol (`Symbol.iterator` & Iterator Objects)

`for (const x of iterable)`, spread `[...iterable]`, `Array.from(iterable)`, `const [a, b] = iterable`, and `new Set(iterable)` all consume the **iterable protocol**. An iterable is simply an object with a method keyed by the well-known symbol `Symbol.iterator` that returns an **iterator**, which is an object with a `next()` method returning `{ value, done }`.

```text
iterable (obj with [Symbol.iterator]) ──call──► iterator object
                                                   │
for (const x of iterable) { ... }                  ├─ next() -> { value: v0, done: false }
                                                   ├─ next() -> { value: v1, done: false }
                                                   └─ next() -> { value: undefined, done: true }
                                                                      (stops for..of)
Spread [...iterable] / destructuring / Array.from():
  call [Symbol.iterator]() -> repeatedly call next() until done: true -> collect values
```

Built-in iterables include `Array`, `String`, `Map`, `Set`, `TypedArray`, `arguments`, Node streams, and **generators**. Objects like `{ a: 1 }` are **not** iterable by default.

```javascript
const range = {
  from: 1,
  to: 4,
  [Symbol.iterator]() {                 // called once per iteration
    let current = this.from;
    const last = this.to;
    return {
      next() {                          // called once per value
        return current <= last
          ? { value: current++, done: false }
          : { value: undefined, done: true };
      },
    };
  },
};

console.log([...range]);               // Output: [ 1, 2, 3, 4 ]
console.log(Array.from(range, n => n * 2)); // Output: [ 2, 4, 6, 8 ]
const [a, ...rest] = range;
console.log(a, rest);                  // Output: 1 [ 2, 3, 4 ]
for (const n of range) {
  if (n === 2) break;                  // break stops calling next()
  console.log("first loop hit:", n);   // Output: first loop hit: 1
}
```

A manual `next()` call shows the protocol directly. Once an iterator returns `{ done: true }`, it is **exhausted** and stays done forever; each `[Symbol.iterator]()` call on a proper iterable returns a **fresh iterator** (arrays, Sets, Maps, and our `range` above all do this).

```javascript
const it = ["a", "b"][Symbol.iterator]();
console.log(it.next());                // Output: { value: 'a', done: false }
console.log(it.next());                // Output: { value: 'b', done: false }
console.log(it.next());                // Output: { value: undefined, done: true }
console.log(it.next());                // Output: { value: undefined, done: true }
console.log(typeof [][Symbol.iterator], typeof "abc"[Symbol.iterator]); // Output: function function
```

Built-ins that consume or respect iterables: `for...of`, spread `...x`, `Array.from(x)`, destructuring, `Promise.all(iterable)`, `Promise.race(iterable)`, `new Map(entries)`, `new Set(values)`, `Object.fromEntries(entries)`, `yield*`, and `for await...of` (async iterables). `Iterator.from(x)` (ES2025+) wraps legacy iterators; `Iterator.prototype.map/filter/take` provide lazy helper pipelines where supported.

> **Famous Trap + Official Fix**
> A plain object `{ from: 1, to: 3 }` throws `TypeError: range is not iterable` when used in `for...of` or spread, and returning `{ value, done }` incorrectly (e.g., forgetting `done: true` at the end) causes an **infinite loop** that freezes the tab. **Official Fix:** implement `[Symbol.iterator]()` explicitly (or generate values with `function*`), always return `{ value: undefined, done: true }` when finished, and remember that an iterator object which is also iterable should return itself from `[Symbol.iterator]() { return this; }` (generators do this automatically).

### 2. Generators (`function*`): Pausable Functions & Lazy Sequences

A generator function is declared with `function*` and returns a **generator object** immediately — its body does **not** execute until `.next()` is called. Execution runs until the next `yield`, pauses while **preserving all local variables and the call stack**, then resumes exactly there on the following `.next()`.

```text
function* counter() {                call: const g = counter();
  console.log("start");                -> NO body code runs yet!
  yield 1;                             g: suspended at "before start"
  console.log("between");
  yield 2;                           g.next() -> logs "start", returns { value: 1, done: false }
  console.log("end");                  g.next() -> logs "between",   returns { value: 2, done: false }
}                                      g.next() -> logs "end",       returns { value: undefined, done: true }
```

```javascript
function* counter() {
  console.log("start");
  yield 1;
  console.log("between");
  yield 2;
  console.log("end");
}

const g = counter();                   // nothing logged yet!
console.log(g.next());                 // Output: start
                                       //         { value: 1, done: false }
console.log(g.next());                 // Output: between
                                       //         { value: 2, done: false }
console.log(g.next());                 // Output: end
                                       //         { value: undefined, done: true }
console.log(g.next());                 // Output: { value: undefined, done: true }  (stays exhausted)
```

Because generators are lazy and hold nearly **O(1) memory**, they can model infinite sequences safely as long as consumers take only finitely many values:

```javascript
function* naturals() {
  let n = 0;
  while (true) yield n++;
}

function* take(iterable, limit) {
  if (limit <= 0) return;
  let count = 0;
  for (const value of iterable) {
    yield value;
    if (++count >= limit) return;      // return() ends the generator cleanly
  }
}

console.log([...take(naturals(), 5)]);  // Output: [ 0, 1, 2, 3, 4 ]
console.log([...take(naturals(), 3)]);  // Output: [ 0, 1, 2 ]  (fresh generator each time)
```

`return` inside a generator ends iteration with `{ value: returnedValue, done: true }`, and the consumer's `break` calls `.return()` on the iterator, which triggers `finally` blocks inside the generator.

```javascript
function* guarded() {
  try {
    yield "first";
    yield "second";
  } finally {
    console.log("cleanup runs even on break/return");
  }
}
for (const value of guarded()) {
  console.log("got", value);           // Output: got first
  break;                               // triggers finally
}                                      // Output: cleanup runs even on break/return
```

### 3. Two-Way Communication, `yield*` Delegation & Lazy Pipelines

`yield` is an **expression**: the value passed to the next `.next(arg)` becomes the result of the paused `yield`. That turns a generator into a coroutine that can receive commands and reply.

```javascript
function* calculator() {
  let total = 0;
  while (true) {
    const command = yield total;       // receives argument from next(...)
    if (command === undefined) return total;
    const [op, n] = command;
    if (op === "add") total += n;
    else if (op === "mul") total *= n;
  }
}

const calc = calculator();
console.log(calc.next());              // Output: { value: 0, done: false }
console.log(calc.next(["add", 5]));    // Output: { value: 5, done: false }
console.log(calc.next(["mul", 3]));    // Output: { value: 15, done: false }
console.log(calc.next());              // Output: { value: 15, done: true }
```

`yield*` **delegates** to another iterable, forwarding every `next()` call and its values; it is perfect for composing generators, flattening nested trees, and writing custom iterables:

```javascript
function* inner() {
  yield "b";
  yield "c";
}
function* outer() {
  yield "a";
  yield* inner();                       // delegate to inner generator
  yield* ["d", "e"];                    // delegate to any iterable
  return "done";
}
console.log([...outer()]);              // Output: [ 'a', 'b', 'c', 'd', 'e' ]

// Lazy pipeline: nothing runs until consumed
function* mapGen(iterable, fn) {
  for (const x of iterable) yield fn(x);
}
function* filterGen(iterable, pred) {
  for (const x of iterable) if (pred(x)) yield x;
}
function* range(start, end, step = 1) {
  for (let i = start; i < end; i += step) yield i;
}
const evensDoubled = mapGen(filterGen(range(0, 20), n => n % 2 === 0), n => n * 2);
console.log([...take(evensDoubled, 4)]); // Output: [ 0, 4, 8, 12 ]  (only first 4 computed)
```

A generator can also be driven manually with `.throw(err)` to inject an error at the paused `yield` (inside a `try/catch` in the generator) and `.return(value)` to finish early. Combined with `Map`/`Set`, generators make **custom iterable data structures** trivial:

```javascript
function* entriesDeep(obj, prefix = "") {
  for (const [key, value] of Object.entries(obj)) {
    const path = prefix ? `${prefix}.${key}` : key;
    if (value && typeof value === "object" && !Array.isArray(value)) {
      yield* entriesDeep(value, path);
    } else {
      yield [path, value];
    }
  }
}
console.log([...entriesDeep({ a: 1, b: { c: 2, d: [3, 4] } })]);
// Output: [ [ 'a', 1 ], [ 'b.c', 2 ], [ 'b.d', [ 3, 4 ] ] ]
```

> **Famous Trap + Official Fix**
> Generators are **single-use iterators**: after `const g = range(0, 3)` is fully consumed (or after a `for...of` loop exhausts it), `[...g]` is `[]` forever. Reusing the same generator variable looks like "data disappeared". **Official Fix:** create a **fresh generator each time** you iterate (make a helper `function* makeRange(...)` and call `makeRange(0, 3)` per consumer), or materialize with `const arr = [...g]` if you need to iterate multiple times. The same applies to custom iterator objects — `[Symbol.iterator]()` should return a new iterator unless the object is intentionally a one-shot iterator.

### 4. Async Generators (`async function*`) & Full-Stack Streaming Connection

An **async generator** can `yield` promises/values and `await` inside its body; calling it returns an **async iterator** whose `next()` returns a `Promise<{ value, done }>`. Consume it with `for await (const chunk of stream)`. This is the native JS idiom for **LLM token streams, paginated APIs, SSE, database cursors, and file reads**.

```text
async function* tokenStream(prompt) {
  await connect();            ──┐
  yield "Once";                 │ async iterator
  await delay(10);              │ for await...of awaits each next()
  yield " upon";                │ and runs sequentially, respecting backpressure
  yield " a time."            ──┘
}

for await (const token of tokenStream("story")) {
  render(token);              // begins rendering as soon as "Once" resolves
}
```

```javascript
function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

async function* countdown(from) {
  for (let i = from; i > 0; i--) {
    await delay(5);                    // simulate I/O or token latency
    yield i;
  }
}

async function* merge(...sources) {
  for (const source of sources) {
    yield* source;                     // yield* works with async iterables in async generators
  }
}

async function run() {
  const out = [];
  for await (const n of merge(countdown(2), countdown(3))) out.push(n);
  console.log(out);                    // Output: [ 2, 1, 3, 2, 1 ]
}
run();
```

Async iterables use `Symbol.asyncIterator` (a generator decorated with `async` gets this automatically). You can also create them manually (`{ [Symbol.asyncIterator]() { return { next: async () => ... }; } }`). On the Web Platform, `ReadableStream` implements async iteration in modern browsers and Node; Node `Readable` streams are async iterables too.

| Feature | Sync iterator | Async iterator |
|---|---|---|
| Symbol key | `Symbol.iterator` | `Symbol.asyncIterator` |
| `next()` returns | `{ value, done }` | `Promise<{ value, done }>` |
| Consume with | `for...of`, spread, destructuring | `for await...of` only |
| Generator syntax | `function*` | `async function*` |
| `yield*` accepts | sync iterables | sync or async iterables |
| Typical use | Arrays, Maps, custom lazy pipelines | LLM streams, pagination, sockets, files |

**Full-Stack / Frontend Connection:** Frontend UIs should render streamed tokens incrementally instead of waiting for the full response: wrap `fetch()`'s `response.body` in an async iterator (or use `for await (const event of sseStream)`), and cancel via `AbortSignal` when the user navigates away — the generator's `finally` block closes the connection. Backend endpoints can consume an async generator from an LLM SDK and pipe tokens straight to the HTTP response, applying backpressure naturally because the producer only advances when the consumer awaits the next chunk. Cursor pagination (`async function* pages(url)`) and rate-limited queues also become clean `for await` loops with zero manual promise chains.
""",
            "builtins": [
                {"name": "Symbol.iterator / Symbol.asyncIterator", "signature": "*[Symbol.iterator]() { yield ...; }", "summary": "Well-known symbols making custom objects usable with for..of/spread or for await..of."},
                {"name": "function* / yield", "signature": "function* gen() { yield 1; }", "summary": "Declares a generator returning a paused, single-use iterator; yield suspends state."},
                {"name": "Generator.prototype.next / return / throw", "signature": "gen.next(value)", "summary": "Resumes (and optionally sends a value), finishes early, or injects an error at the paused yield."},
                {"name": "yield*", "signature": "yield* inner()", "summary": "Delegates iteration to another iterable or generator, forwarding values and done state."},
                {"name": "Array.from(iterable, mapFn)", "signature": "Array.from(new Set([1,2,2]))", "summary": "Materializes any iterable (or array-like) into a new array with an optional mapping function."},
                {"name": "for...of / for await...of", "signature": "for await (const chunk of stream) { ... }", "summary": "Consumes sync or async iterables, awaiting each next result in async loops."},
                {"name": "async function*", "signature": "async function* tokens() { yield await next(); }", "summary": "Creates an async iterator suited to streaming, pagination and backpressure."},
                {"name": "ReadableStream async iteration", "signature": "for await (const chunk of response.body) {}", "summary": "Web/Node stream objects are async iterables for streaming response bodies."}
            ],
            "starter": r"""function* range(start, end, step = 1) {
  for (let i = start; i < end; i += step) yield i;
}

const deck = {
  cards: ["Fool", "Lovers", "Chariot"],
  *[Symbol.iterator]() { yield* this.cards; },
};

console.log("range:", [...range(0, 10, 2)]);
console.log("custom iterable:", [...deck]);

const g = range(1, 3);
console.log("manual next:", g.next().value, g.next().value, "| exhausted:", g.next().done);
console.log("reusing exhausted generator:", [...g]);

function* calculator() {
  let total = 0;
  while (true) {
    const cmd = yield total;
    if (cmd === undefined) return total;
    if (cmd[0] === "add") total += cmd[1];
    if (cmd[0] === "mul") total *= cmd[1];
  }
}
const calc = calculator();
calc.next();
console.log("two-way add 5:", calc.next(["add", 5]).value, "| mul 3:", calc.next(["mul", 3]).value);

function* naturals() { let n = 0; while (true) yield n++; }
function* take(it, limit) {
  let count = 0;
  for (const v of it) {
    yield v;
    if (++count >= limit) return;
  }
}
console.log("lazy take:", [...take(naturals(), 5)]);

const node = { cards: ["Star", "Moon"] };
node[Symbol.iterator] = deck[Symbol.iterator];
console.log("spread iterable:", [...node], "| from:", Array.from(range(0, 3), n => n * 10));

(async () => {
  async function* ticker(limit) {
    for (let i = 1; i <= limit; i++) await Promise.resolve(i);
  }
  const seen = [];
  for await (const tick of ticker(3)) seen.push(tick);
  console.log("async generator stream:", seen);
})();
""",
            "quiz": [
                {
                    "id": "js-m05-q1", "kind": "concept",
                    "question": "Which method makes a custom JS object usable inside `for (const x of obj)` and `[...obj]`?",
                    "options": ["toArray()", "[Symbol.iterator]() returning an iterator with next()", "forEach()", "next() on the object itself"],
                    "answer": 1,
                    "explanation": "The iterable protocol looks up `obj[Symbol.iterator]()` and calls the returned iterator's `next()` until `done: true`."
                },
                {
                    "id": "js-m05-q2", "kind": "predict",
                    "question": "What does calling `const g = range(1, 5); console.log('after');` execute immediately?",
                    "options": ["Runs the entire loop, logs values, then 'after'", "Logs only 'after' — calling a generator returns a suspended generator object and runs no body code until `.next()`", "Logs 'after' before running the loop inline", "Throws TypeError: range is not a function"],
                    "answer": 1,
                    "explanation": "Generator calls are lazy: they create a paused generator object. The body starts executing only on the first `.next()` or iteration."
                },
                {
                    "id": "js-m05-q3", "kind": "predict",
                    "question": "What does this print?",
                    "code": "function* g() { yield 1; yield 2; }\nconst it = g();\nconsole.log(it.next().value, it.next().value);\nconsole.log([...it].length, [...it].length);",
                    "options": ["1 2 then 0 0", "1 2 then 2 2", "1 2 then 0 2", "1 2 then throws"],
                    "answer": 0,
                    "explanation": "After two `.next()` calls the generator is exhausted. Iterating the same generator object again yields no values, so both spreads produce empty arrays (length 0)."
                },
                {
                    "id": "js-m05-q4", "kind": "bug",
                    "question": "A helper `function* ids() { yield 1; yield 2; }` is stored in `const stream = ids();` and a dashboard iterates `[...stream]` on every refresh, but after the first refresh the list is always empty. What is the fix?",
                    "options": ["Add `async` to the loop", "Create a fresh generator per refresh (`[...ids()]`) or materialize once with `const idsList = [...stream]`", "Call `stream.next()` twice before spreading", "Replace `yield` with `return`"],
                    "answer": 1,
                    "explanation": "Generator objects are single-use iterators; once exhausted, every later `.next()` returns `{ done: true }`. Call the generator function again for each independent iteration."
                },
                {
                    "id": "js-m05-q5", "kind": "concept",
                    "question": "What loop syntax consumes an `async function*` stream of LLM tokens in JavaScript?",
                    "options": ["for (const t of stream)", "for await (const t of stream)", "while (await stream)", "stream.mapAwait(...)"],
                    "answer": 1,
                    "explanation": "`for await...of` awaits each `next()` Promise returned by the async iterator (`Symbol.asyncIterator`) and stops when `done: true`."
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
            "summary": "Why `Promise.then` ALWAYS runs before `setTimeout(..., 0)`, starvation traps, rendering, and `queueMicrotask`.",
            "body_md": r"""### 1. The Runtime Mental Model: One Thread, Many Queues

JavaScript runs **single-threaded** on the main thread: one call stack, one heap, plus host APIs (browser Web APIs or Node's libuv). Async callbacks are queued and only executed when the stack is empty. The **event loop** repeatedly drains queues in a strict priority order:

```text
          ┌────────────────────────────────────────────────────────────────────┐
          │  JS Engine (main thread)                                           │
          │                                                                    │
  sync ──►│  CALL STACK                      HEAP                              │
  code    │  ┌──────────────┐           ┌────────────────┐                    │
          │  │ main()       │           │ objects,       │                    │
          │  │ fetch handler│           │ closures,      │                    │
          │  └──────────────┘           │ promises       │                    │
          │                                                                    │
          └───────────▲──────────────────────────────────────┬─────────────────┘
                      │ callback pushed                      │ async work handed off
                      │ when stack empties                   ▼
          ┌───────────┴────────────┐          ┌───────────────────────────────┐
          │ MICROTASK QUEUE (FIFO) │          │ Host APIs / libuv threads     │
          │ Promise.then()         │          │ setTimeout, fetch, fs, I/O     │
          │ await continuations    │          │ DOM events, network, timers    │
          │ queueMicrotask()       │          └───────────────┬───────────────┘
          │ MutationObserver       │                          │ completed work
          └───────────▲────────────┘                          ▼
                      │ drained FULLY after every macrotask ┌──────────────────┐
                      │ before the next macrotask           │ MACROTASK QUEUE  │
                      └─────────────────────────────────────┤ setTimeout       │
                                                            │ I/O callbacks    │
                                                            │ UI events        │
                                                            │ setImmediate     │
                                                            └──────────────────┘
```

The event loop cycle (HTML spec simplification): run one macrotask → drain **all** microtasks (including newly queued ones) → optionally render (`requestAnimationFrame` → style/layout/paint) → pick the next macrotask. Node.js has the same microtask behavior but loops through phases (timers, pending, poll, check/`setImmediate`, close) and adds `process.nextTick`, which drains **before** Promise microtasks.

| Queue | Examples | When drained | Can starve rendering? |
|---|---|---|---|
| Call stack | Synchronous code, `console.log` | Immediately | N/A (runs to completion) |
| `nextTick` queue (Node) | `process.nextTick(fn)` | Before Promise microtasks, after each operation | Yes if recursive |
| Microtask queue | `Promise.then`, `await`, `queueMicrotask` | After each stack unwinds, **all** of them | Yes if recursive |
| Macrotask queue | `setTimeout`, `setInterval`, I/O, UI events | One task at a time between microtask drains | No (one at a time) |
| Animation frame | `requestAnimationFrame` | Before next paint (browser) | No |

> **Famous Trap + Official Fix**
> `setTimeout(fn, 0)` does **not** run "right away" or before promises — it queues a macrotask that waits for the current sync code **and every pending microtask**, and browsers clamp minimum delay (often 4ms after nested timers). And recursive microtasks (`Promise.resolve().then(loop)`) starve timers and paint forever. **Official Fix:** never assume timing with `0` — use promises for "after current operation" (`await Promise.resolve()` / `queueMicrotask`), use `setTimeout` only when you truly need a separate macrotask (or chunking/yielding), and break long work into chunks with `setTimeout(step, 0)`, `scheduler.yield()`, or `MessageChannel` instead of chaining microtasks.

### 2. Microtasks vs Macrotasks: Predict-the-Order Drills

Drill 1 — sync → microtasks → macrotask:

```javascript
const order = [];
order.push("1 sync start");
setTimeout(() => order.push("5 timeout"), 0);
Promise.resolve().then(() => order.push("3 promise.then"));
order.push("2 sync end");
queueMicrotask(() => order.push("4 queueMicrotask"));
// After the current script finishes, the console logs the final array.
setTimeout(() => console.log(order), 0);
// Output: [ '1 sync start', '2 sync end', '3 promise.then', '4 queueMicrotask', '5 timeout' ]
```

Why? The entire top-level script is one macrotask. `2` runs before the stack empties. Then the microtask queue drains in FIFO order: `3` then `4`. Only then does the next macrotask run: `5`.

Drill 2 — promises created inside a macrotask vs microtasks scheduled during microtask drain:

```javascript
console.log("A");
setTimeout(() => {
  console.log("B: timeout");
  Promise.resolve().then(() => console.log("C: promise inside timeout"));
}, 0);
Promise.resolve()
  .then(() => {
    console.log("D: then 1");           // queues the next then in same drain
  })
  .then(() => console.log("E: then 2"));
console.log("F");
// Output: A
//         F
//         D: then 1
//         E: then 2
//         B: timeout
//         C: promise inside timeout
```

Microtasks queued *while draining microtasks* are appended and drained in the **same** cycle, which is why `E` still comes before `B`. Every new macrotask gets its own full microtask drain afterwards (`C` after `B`).

Drill 3 — `process.nextTick` vs Promise vs `setImmediate` in Node.js:

```javascript
setTimeout(() => console.log("1 timeout"), 0);
setImmediate(() => console.log("2 immediate"));
Promise.resolve().then(() => console.log("3 promise"));
queueMicrotask(() => console.log("4 microtask"));
process.nextTick(() => console.log("5 nextTick"));
console.log("6 sync");
// Output: 6 sync
//         5 nextTick
//         3 promise
//         4 microtask
//         1 timeout / 2 immediate  (order of these two can vary in the main module)
```

`process.nextTick` drains before Promise microtasks (`5` before `3` before `4`), while `setTimeout(0)` vs `setImmediate` order is nondeterministic in the main module (inside an I/O callback, `setImmediate` always wins — Module 8 covers this).

### 3. `await` Desugaring, `queueMicrotask`, Starvation & Rendering

`async` functions execute **synchronously until the first `await`**. `await value` always suspends and schedules the continuation as a microtask, even when `value` is not a thenable. That means everything after `await` runs later than all synchronous code, but before any `setTimeout`.

```javascript
async function run() {
  console.log("1: async start");       // runs synchronously when called
  await 0;                            // always suspends, even for a plain number
  console.log("3: after await");      // resumes as a microtask
}

console.log("0: before call");
run();
console.log("2: after call");
setTimeout(() => console.log("5: timeout"), 0);
Promise.resolve().then(() => console.log("4: promise microtask"));
// Output: 0: before call
//         1: async start
//         2: after call
//         3: after await
//         4: promise microtask
//         5: timeout
```

`await` is roughly equivalent to `Promise.resolve(value).then(restOfFunction)`, which is why the continuation (`3`) joins the microtask queue ahead of the separately scheduled `4` (registered later). An unhandled rejection inside an async function becomes a rejected Promise; uncaught rejections fire `unhandledrejection` (browser) or crash the process (Node default).

**Starvation trap:** because the microtask queue is drained to empty before timers/paint, an infinitely self-scheduling microtask locks the UI forever — clicks, typing, timers, and rendering never run:

```javascript
// DANGER: freezes the tab / hangs Node forever
function spin() {
  Promise.resolve().then(spin);   // microtask schedules another microtask
}
// spin();
```

> **Famous Trap + Official Fix**
> `while (Date.now() - start < 100) {}` or an infinite Promise chain blocks rendering: the browser cannot paint before the stack empties, and microtask loops never let the macrotask queue advance. **Official Fix:** yield to the macrotask queue between chunks (`await new Promise(r => setTimeout(r, 0))`), use `scheduler.yield()` where supported, or move heavy CPU work to a Web Worker / Node `worker_threads`. Use `queueMicrotask` only for short "after current DOM mutation" coordination — never for large loops.

`queueMicrotask(fn)` explicitly enqueues a microtask without creating a Promise. It is useful for "run after the current stack, before paint and timers" logic (e.g., batching notifications). Compare `setTimeout(fn, 0)` (macrotask) with `queueMicrotask(fn)` (microtask) and `requestAnimationFrame(fn)` (runs before the next paint in the browser):

```text
Renderer frame order (browser):
  task queue macrotask ──► microtasks drain ──► rAF callbacks ──► style/layout/paint ──► (next frame)
```

### 4. Full-Stack / Frontend Connection: Chunking Long Tasks & Node I/O

**Frontend:** a synchronous 300ms JSON sort or regex freezes scrolling and input. Break work into slices and yield between them:

```javascript
async function processInChunks(items, work, chunkSize = 500) {
  const results = [];
  for (let i = 0; i < items.length; i += chunkSize) {
    const slice = items.slice(i, i + chunkSize);
    for (const item of slice) results.push(work(item));
    await new Promise(resolve => setTimeout(resolve, 0)); // yield a macrotask
  }
  return results;
}
// In modern browsers: if (globalThis.scheduler?.yield) await scheduler.yield();
console.log(typeof processInChunks);  // Output: function
```

Microtasks are ideal for **coalescing state updates** in the same tick (React batches updates, then flushes); macrotasks (`setTimeout`) let the browser **paint** between frames. A common UI bug is showing a "Loading…" spinner inside the same synchronous task as heavy work: the DOM never paints before the work finishes. Deferring heavy work with `setTimeout` or `requestAnimationFrame` (after setting the spinner and awaiting a frame) lets the spinner appear.

**Backend (Node.js):** the event loop phases explain server behavior:

| Phase / API | What runs | Notes |
|---|---|---|
| Timers | `setTimeout` / `setInterval` due callbacks | Delayed by busy loop/microtasks |
| Poll | I/O callbacks, incoming HTTP requests | Blocks waiting for I/O if no timers/immediates |
| Check | `setImmediate` callbacks | Runs right after poll phase |
| Close | socket close callbacks | e.g., `socket.on("close")` |
| Microtasks | `process.nextTick`, Promise jobs | After each phase/task, before next phase |

```javascript
const fs = require("fs");
setTimeout(() => console.log("timeout"), 0);
setImmediate(() => console.log("immediate"));
fs.readFile(__filename, () => {
  setTimeout(() => console.log("timeout inside I/O"), 0);
  setImmediate(() => console.log("immediate inside I/O"));
  process.nextTick(() => console.log("nextTick inside I/O"));
});
console.log("sync top-level");        // Output: sync top-level
// Later: immediate inside I/O runs BEFORE timeout inside I/O, and nextTick fires first
// (immediate / timeout at top level may swap order depending on startup timing)
```

**Rules for full-stack developers:** never call synchronous `fs.readFileSync`, `zlib.gzipSync`, or `crypto.pbkdf2Sync` inside a hot request handler — they block all other connections. Use async fs/crypto or worker threads for CPU-bound tasks (hashing, image processing, parsing large payloads). In the browser, use `AbortController`, `requestIdleCallback`, and `scheduler.yield`; on the server, monitor event-loop lag (`perf_hooks.monitorEventLoopDelay`) to detect blocking tasks before they cause p99 latency spikes.
""",
            "builtins": [
                {"name": "setTimeout / clearTimeout", "signature": "const id = setTimeout(fn, 0); clearTimeout(id);", "summary": "Queues a macrotask to run after the delay once the stack and microtasks are empty."},
                {"name": "setInterval / clearInterval", "signature": "const id = setInterval(poll, 1000);", "summary": "Repeats a macrotask on a timer; clear it to avoid leaks and overlapping async work."},
                {"name": "queueMicrotask(fn)", "signature": "queueMicrotask(() => flush());", "summary": "Schedules a callback in the microtask queue right after the current stack unwinds."},
                {"name": "Promise.resolve().then(fn)", "signature": "Promise.resolve().then(afterTick)", "summary": "Standard way to schedule a Promise job in the microtask queue."},
                {"name": "process.nextTick(fn) (Node)", "signature": "process.nextTick(() => init())", "summary": "Node-only queue drained before Promise microtasks after the current operation."},
                {"name": "setImmediate(fn) (Node)", "signature": "setImmediate(() => onPollDone())", "summary": "Runs in the check phase right after the poll phase; deterministic inside I/O callbacks."},
                {"name": "requestAnimationFrame(fn)", "signature": "requestAnimationFrame(renderFrame)", "summary": "Browser callback run before the next repaint; pause between frames with rAF loops."},
                {"name": "scheduler.yield() / MessageChannel", "signature": "await scheduler.yield()", "summary": "Modern ways to yield control so rendering/input can run during chunked work."}
            ],
            "starter": r"""const order = [];
order.push("1:sync start");

setTimeout(() => {
  order.push("6:macrotask timeout");
  console.log("Execution order:", order.join(" -> "));
}, 0);

Promise.resolve().then(() => order.push("4:promise.then"));
queueMicrotask(() => order.push("5:queueMicrotask"));
process.nextTick(() => order.push("2:nextTick"));
order.push("3:sync end");

console.log("Sync log:", order.slice(0, 2).join(" | "));
console.log("Queued microtasks before stack empties:", order.length === 2);
""",
            "quiz": [
                {
                    "id": "js-m06-q1", "kind": "predict",
                    "question": "What order do these log?",
                    "code": "setTimeout(() => console.log('A'), 0);\nPromise.resolve().then(() => console.log('B'));\nconsole.log('C');",
                    "options": ["A, B, C", "C, A, B", "C, B, A", "B, C, A"],
                    "answer": 2,
                    "explanation": "Sync `C` runs first, then the microtask queue drains `B`, and only then does the `setTimeout` macrotask `A` run."
                },
                {
                    "id": "js-m06-q2", "kind": "predict",
                    "question": "What does this print?",
                    "code": "console.log(1);\nsetTimeout(() => console.log(2), 0);\nPromise.resolve().then(() => { console.log(3); });\n(async () => { console.log(4); await 0; console.log(5); })();\nconsole.log(6);",
                    "options": ["1 4 6 3 5 2", "1 6 4 3 5 2", "1 4 6 5 3 2", "1 4 3 5 6 2"],
                    "answer": 0,
                    "explanation": "Sync logs `1`, then the async IIFE runs immediately until `await 0`, logging `4`, then sync `6` runs -> `1 4 6`. The microtask queue drains the `.then` callback queued earlier (`3`) before the async continuation (`5`), and the timeout macrotask logs `2` last -> `1 4 6 3 5 2`."
                },
                {
                    "id": "js-m06-q3", "kind": "bug",
                    "question": "What happens if a microtask recursively schedules itself forever via `Promise.resolve().then(loop)`?",
                    "options": ["The browser yields after 16ms", "It starves the event loop forever — timers, input events and rendering never get a turn", "Node stops after 100 calls", "It runs on a background thread"],
                    "answer": 1,
                    "explanation": "The engine drains the entire microtask queue before moving to macrotasks or paint, so an infinite microtask chain blocks timers and UI rendering completely."
                },
                {
                    "id": "js-m06-q4", "kind": "concept",
                    "question": "Can a `setTimeout` callback interrupt a synchronous `for` loop halfway through?",
                    "options": ["Yes, after the timer expires", "No — JavaScript is run-to-completion; timers only fire after the current call stack empties", "Only in Node.js", "Only if the delay is 0"],
                    "answer": 1,
                    "explanation": "JavaScript never preempts a running function on the main thread; the event loop only picks queued tasks when the stack is empty."
                },
                {
                    "id": "js-m06-q5", "kind": "concept",
                    "question": "Which statement about `queueMicrotask(fn)` vs `setTimeout(fn, 0)` is TRUE?",
                    "options": ["Both run in the same queue in FIFO order", "`queueMicrotask` runs in the microtask queue before paint/timers, while `setTimeout(fn, 0)` runs as a later macrotask", "`setTimeout(fn, 0)` always runs before `queueMicrotask`", "`queueMicrotask` is Node-only"],
                    "answer": 1,
                    "explanation": "Microtasks drain completely after the current stack before any macrotask; `setTimeout(..., 0)` queues a macrotask that must wait for that drain and potentially a paint frame."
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
            "summary": "Avoiding sequential `await` waterfalls, `Promise.all` vs `allSettled` vs `race`/`any`, and cancelling requests.",
            "body_md": r"""### 1. Promise States, Transitions & Combinators

A `Promise` is a state machine representing a future value. It starts **pending** and can settle **once** — either **fulfilled** with a value or **rejected** with a reason; after settling, its state and value never change. `.then(onFulfilled, onRejected)` returns a **new promise** (enabling chaining), `.catch(fn)` is sugar for `.then(undefined, fn)`, and `.finally(fn)` runs on both outcomes while passing the original result/rejection through.

```text
                 new Promise((resolve, reject) => ...)
                                    │
                              ┌─────▼─────┐
                              │  PENDING  │   (then callbacks queued, not called yet)
                              └──┬─────┬──┘
                    resolve(v)  │     │  reject(err) / throw
                                 ▼     ▼
                    ┌───────────────┐ ┌───────────────┐
                    │  FULFILLED    │ │  REJECTED     │
                    │  value: v     │ │  reason: err  │
                    └───────┬───────┘ └───────┬───────┘
                            └──── then(a, b) ─┘
                                       │ returns NEW promise
                                       ▼
                        .then(v => transform(v))  ──► unwraps returned promise/thenable
                        .catch(err => recover(err)) ──► recovered value continues chain
```

**Combinators** take an iterable of promises (or values) and return a single promise:

| Combinator | Resolves when | Rejects when | Use case |
|---|---|---|---|
| `Promise.all(iterable)` | All fulfill | **First** rejection (fail-fast) | All-or-nothing batch (dependency preload) |
| `Promise.allSettled(iterable)` | All settle (never rejects) | Never | Partial results, dashboards, bulk jobs |
| `Promise.race(iterable)` | First settles (fulfill or reject) | First settles rejected | Timeout wrapper against a slow promise |
| `Promise.any(iterable)` | First **fulfills** | All reject (`AggregateError`) | Fastest healthy CDN/mirror |
| `Promise.withResolvers()` (ES2024) | Returns `{ promise, resolve, reject }` | n/a | Expose resolve/reject outside executor |

```javascript
const ok = v => Promise.resolve(v);
const fail = msg => Promise.reject(new Error(msg));
const wait = (ms, v) => new Promise(r => setTimeout(() => r(v), ms));

async function demos() {
  console.log(await Promise.all([ok(1), ok(2), ok(3)]));        // Output: [ 1, 2, 3 ]

  const settled = await Promise.allSettled([ok("a"), fail("boom"), ok("c")]);
  console.log(settled.map(r => r.status));
  // Output: [ 'fulfilled', 'rejected', 'fulfilled' ]
  console.log(settled[1].reason.message);                      // Output: boom

  console.log(await Promise.race([wait(20, "slow"), wait(5, "fast")])); // Output: fast
  console.log(await Promise.any([fail("s1"), wait(5, "mirror-2"), fail("s3")])); // Output: mirror-2

  const { promise, resolve } = Promise.withResolvers();
  resolve(42);
  console.log(await promise);                                  // Output: 42
}
demos();
```

`Promise.resolve(p)` returns `p` itself if it is already a native promise; `Promise.reject(err)` creates an already-rejected promise. Thenables (objects with a callable `.then`) are adopted and resolved recursively — including async functions and library query builders.

**Anti-pattern:** the Promise constructor executor is synchronous and should only wrap callbacks; passing an `async` function (`new Promise(async (resolve) => ...)`) and forgetting to return/await inside causes double-settlement or swallowed errors. Also never leave a rejected promise unobserved: in Node it triggers `unhandledRejection` and can crash the process; attach `.catch` or `await` inside `try/catch`.

```javascript
// BAD: async executor + swallowed rejection pattern
const bad = new Promise(async (resolve, reject) => {
  try { resolve(await Promise.reject(new Error("lost"))); } catch (e) { /* swallowed! */ }
});
// GOOD: just call the async function directly
const good = (async () => { throw new Error("propagates"); })();
good.catch(e => console.log("caught:", e.message)); // Output: caught: propagates
```

> **Famous Trap + Official Fix**
> `Promise.all([...])` is often accidentally used for independent tasks where *one* failure should not discard the other successful results; it rejects on the first failure while the others keep running silently. **Official Fix:** use `Promise.allSettled` when you need every outcome (and inspect each `result.status`), `Promise.any` when the first success wins, or attach individual `.catch` handlers when partial failures are acceptable. Conversely, don't use `allSettled` when a missing required dependency should abort the whole operation.

### 2. `async`/`await` Desugaring & Avoiding Sequential Waterfalls

`async function` always returns a `Promise`; `return x` resolves it with `x`, and `throw err` rejects it. `await p` pauses the function until `p` settles, then resumes as a **microtask** (Module 6). Inside `try/catch`, `await` turns rejections into catchable exceptions — dramatically simpler than chained `.then().catch()`.

The most common performance bug in async code is awaiting independent operations **one after another**:

```text
SEQUENTIAL WATERFALL (total = tA + tB + tC)        PARALLEL (total = max(tA, tB, tC))
const a = await fetchA(); // 100ms                  const [a, b, c] = await Promise.all([
const b = await fetchB(); // 100ms                    fetchA(), fetchB(), fetchC()
const c = await fetchC(); // 100ms                  ]);  // all three start together!
// ~300ms latency                                     // ~100ms latency
```

```javascript
async function fetchA() { return "profile"; }
async function fetchB() { return "permissions"; }
async function fetchC() { return "billing"; }

async function sequential() {
  const a = await fetchA();
  const b = await fetchB();
  const c = await fetchC();
  return [a, b, c];
}
async function parallel() {
  const [a, b, c] = await Promise.all([fetchA(), fetchB(), fetchC()]);
  return [a, b, c];
}
Promise.all([sequential(), parallel()]).then(([s, p]) =>
  console.log(s.join(","), "|", p.join(","))
);
// Output: profile,permissions,billing | profile,permissions,billing
```

Key rules:

- Starting a promise begins work immediately; `await` only waits for it. So `const pA = fetchA(); const pB = fetchB(); const a = await pA; const b = await pB;` is also parallel.
- Loop with independent awaits → collect promises with `.map` and `await Promise.all(promises)`; loop with dependent steps (next request needs previous result) → `for...of` with `await`.
- `return await promise` inside an `async` function is only needed inside `try/catch` (to catch its rejection); outside, `return promise` is equivalent and avoids an extra microtask tick.

```javascript
const ids = [1, 2, 3];
async function loadUser(id) { return { id, name: `user-${id}` }; }

async function loadAll() {
  const users = await Promise.all(ids.map(id => loadUser(id))); // start all 3 at once
  return users.map(u => u.name);
}
async function loadSequential() {
  const names = [];
  for (const id of ids) {                                      // dependent sequence
    const user = await loadUser(id);
    names.push(user.name);
  }
  return names;
}
Promise.all([loadAll(), loadSequential()]).then(([a, b]) => console.log(a.join(","), "|", b.join(",")));
// Output: user-1,user-2,user-3 | user-1,user-2,user-3
```

`await` also works on **thenables** and **async iterables** differ: `for await...of` awaits each next chunk sequentially (correct for streams); don't confuse it with `Promise.all` over an async iterable, which would buffer the whole stream.

### 3. Error Handling, `finally`, `Promise.withResolvers` & Cancellation

For robust pipelines: wrap await groups in `try/catch/finally`, convert callback APIs with `Promise.withResolvers`, propagate errors with context, and always support cancellation via `AbortController`/`AbortSignal`.

```javascript
async function loadDashboard() {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(new Error("timeout")), 50);
  let requestTimer;
  const request = new Promise((resolve, reject) => {
    requestTimer = setTimeout(() => resolve({ ok: true }), 200); // slow mock request
    controller.signal.addEventListener("abort", () => reject(controller.signal.reason), { once: true });
  });
  try {
    return await request;
  } catch (err) {
    console.log("dashboard failed:", err.message); // Output: dashboard failed: timeout
    return null;
  } finally {
    clearTimeout(timer);
    clearTimeout(requestTimer);
    console.log("cleanup always runs");            // Output: cleanup always runs
  }
}
loadDashboard();
```

Modern `fetch(url, { signal })` accepts an `AbortSignal` directly; Node and browsers provide `AbortSignal.timeout(ms)` and `AbortSignal.any([...])` (ES2024) so you don't need manual `setTimeout` wiring:

```javascript
const signal = AbortSignal.timeout(5000);           // aborts with TimeoutError after 5s
const combined = AbortSignal.any([signal, userCancelController.signal]);
// fetch("/api/chat", { signal: combined });
console.log(signal instanceof AbortSignal, typeof AbortSignal.any); // Output: true function
```

`finally` does not swallow errors and does not change the resolved value (unless it throws or returns a rejected promise). In `async` functions, `try { ... } finally { cleanup(); }` is ideal for closing files, releasing locks, and clearing loading spinners. `Promise.any` failures produce an `AggregateError` whose `.errors` array holds every rejection reason.

`Promise.withResolvers()` (ES2024) simplifies wrapping event emitters or queues in promise form:

```javascript
function nextEvent(emitter, event) {
  const { promise, resolve, reject } = Promise.withResolvers();
  emitter.once(event, resolve);
  emitter.once("error", reject);
  return promise;
}
```

> **Famous Trap + Official Fix**
> `items.forEach(async (item) => { await save(item); });` looks sequential but is a bug: `forEach` **ignores returned promises** and does not await them, so `save` calls run concurrently, unhandled rejections escape, and code after `forEach` runs before any save finishes. **Official Fix:** use `for (const item of items) { await save(item); }` when order/rate matters, or `await Promise.all(items.map(item => save(item)))` when parallel execution is safe (and batch/concurrency-limit large lists). The same applies to `Array.prototype.map` without `Promise.all`.

### 4. Full-Stack / Frontend Connection: Fetch, Retries, Race Conditions & Cancellation

Frontend data fetching combines everything above: timeouts, retries with exponential backoff plus jitter, partial failures, and cancellation on unmount so stale responses never overwrite newer state.

```javascript
async function fetchJson(url, { retries = 2, timeoutMs = 3000, signal } = {}) {
  for (let attempt = 0; attempt <= retries; attempt++) {
    const timeout = AbortSignal.timeout(timeoutMs);
    const combined = signal ? AbortSignal.any([signal, timeout]) : timeout;
    try {
      const res = await fetch(url, { signal: combined });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      const retryable = !signal?.aborted && attempt < retries && err.name !== "AbortError";
      if (!retryable) throw err;
      const backoff = Math.min(1000 * 2 ** attempt + Math.random() * 200, 5000);
      await new Promise((resolve, reject) => {
        const t = setTimeout(resolve, backoff);
        signal?.addEventListener("abort", () => { clearTimeout(t); reject(signal.reason); }, { once: true });
      });
    }
  }
}
console.log(typeof fetchJson); // Output: function
```

**React race condition:** user types `r`, request A fires; user types `react`, request B fires; A resolves last and overwrites B's results. Fix by aborting the previous request in the effect cleanup (`controller.abort()`) or ignoring stale responses using an `active` boolean flag.

```javascript
useEffect(() => {
  const controller = new AbortController();
  let active = true;
  loadResults(query, { signal: controller.signal })
    .then(data => { if (active) setResults(data); })
    .catch(err => { if (err.name !== "AbortError") setError(err); });
  return () => { active = false; controller.abort(); };
}, [query]);
```

| Backend task | Recommended pattern |
|---|---|
| Fetch 3 independent services for a page | `Promise.allSettled` + default UI per section |
| Try 2 mirrors, use fastest success | `Promise.any` then `.catch` AggregateError |
| Call dependent endpoints (user → orders) | sequential `await` |
| Save 500 records | chunked `Promise.all` with concurrency limit (e.g. 10 at a time) |
| Cancel on navigation/unmount | `AbortController` + effect cleanup / `AbortSignal.timeout` |
| Fire-and-forget metrics | attach `.catch(log)` so rejection never goes unhandled |

On the server, return structured errors from async handlers, use `Promise.allSettled` for fan-out aggregation, guard against unbounded `Promise.all` (thousands of sockets/files can exhaust file descriptors), and propagate client aborts into downstream calls by passing the request `signal` through. Use `finally` to release resources, and prefer `AbortSignal.timeout` over leaked timers.
""",
            "builtins": [
                {"name": "Promise.all / allSettled", "signature": "await Promise.allSettled(jobs)", "summary": "Concurrent combinators: fail-fast when every result is required vs collect all outcomes with statuses."},
                {"name": "Promise.race / any", "signature": "await Promise.any(mirrors)", "summary": "First settled promise (race) vs first fulfilled promise, rejecting with AggregateError if all fail (any)."},
                {"name": "Promise.withResolvers()", "signature": "const { promise, resolve, reject } = Promise.withResolvers();", "summary": "ES2024 helper exposing resolve/reject functions without wrapping logic in an executor."},
                {"name": "Promise.prototype.finally", "signature": "promise.finally(() => cleanup())", "summary": "Runs cleanup on both fulfillment and rejection while passing the original outcome through."},
                {"name": "AbortController / AbortSignal", "signature": "const c = new AbortController(); fetch(url, { signal: c.signal });", "summary": "Standard cooperative cancellation; call c.abort() to signal fetch, streams and custom tasks."},
                {"name": "AbortSignal.timeout / any", "signature": "AbortSignal.any([AbortSignal.timeout(3000), cancel.signal])", "summary": "Built-in timeout signals and combinable signals (ES2024) for fetch and timers."},
                {"name": "async function / await", "signature": "async function load() { return await fetchJson(url); }", "summary": "Syntax that unwraps promises as values, returns a Promise, and converts rejections into throwable exceptions."},
                {"name": "AggregateError", "signature": "Promise.any(...).catch(e => e.errors)", "summary": "Error type holding multiple rejection reasons, produced by Promise.any and reported by Promise.allSettled payloads."}
            ],
            "starter": r"""const delay = (ms, value, rejectWith) =>
  new Promise((resolve, reject) =>
    setTimeout(() => (rejectWith ? reject(rejectWith) : resolve(value)), ms));

async function job(name, ok) {
  await delay(2);
  if (!ok) throw new Error(`${name} failed`);
  return `${name}:ok`;
}

(async () => {
  const settled = await Promise.allSettled([job("api1", true), job("api2", false), job("api3", true)]);
  for (const r of settled) {
    console.log("allSettled:", r.status === "fulfilled" ? r.value : `ERR: ${r.reason.message}`);
  }

  const all = await Promise.all([job("a", true), job("b", true)]);
  console.log("all:", all.join(","));

  const fastest = await Promise.any([delay(30, "slow"), delay(1, "fast")]);
  console.log("any fastest:", fastest);

  const { promise, resolve } = Promise.withResolvers();
  resolve("resolved-manually");
  console.log("withResolvers:", await promise);

  const results = [];
  for (const name of ["seq1", "seq2"]) results.push(await job(name, true));
  console.log("for..of sequential:", results.join(","));

  const parallel = await Promise.all(["p1", "p2"].map(n => job(n, true)));
  console.log("Promise.all(map):", parallel.join(","));

  try {
    await job("timeout-demo", false);
  } catch (err) {
    console.log("caught:", err.message);
  }
})();
""",
            "quiz": [
                {
                    "id": "js-m07-q1", "kind": "concept",
                    "question": "When should you use `Promise.allSettled` instead of `Promise.all`?",
                    "options": ["When you want the results of all independent tasks even if some reject", "When you want sequential execution", "When you only have one promise", "To make promises resolve faster"],
                    "answer": 0,
                    "explanation": "`Promise.all` rejects immediately on the first failure; `allSettled` waits for every promise and returns each outcome as `{ status, value | reason }`."
                },
                {
                    "id": "js-m07-q2", "kind": "predict",
                    "question": "What does this code print?",
                    "code": "async function f() { return 42; }\nconsole.log(f() instanceof Promise);\nf().then(v => console.log(v));",
                    "options": ["true then 42", "42 then undefined", "false then 42", "TypeError"],
                    "answer": 0,
                    "explanation": "Every async function always wraps its return value in a Promise, so `f()` is a Promise resolving to 42; `.then` logs `42` asynchronously."
                },
                {
                    "id": "js-m07-q3", "kind": "bug",
                    "question": "Why is `items.forEach(async (x) => await save(x))` usually a bug?",
                    "options": ["SyntaxError: async arrow functions cannot be passed to forEach", "`Array.prototype.forEach` ignores returned Promises and never awaits them, so save() calls run unawaited and rejections escape", "`forEach` always runs sequentially and blocks the event loop", "`await` is forbidden inside arrow functions"],
                    "answer": 1,
                    "explanation": "Use `for (const x of items) await save(x)` for sequential awaiting or `await Promise.all(items.map(save))` for parallel execution."
                },
                {
                    "id": "js-m07-q4", "kind": "predict",
                    "question": "What does this snippet print?",
                    "code": "Promise.any([\n  Promise.reject(new Error(\"a\")),\n  Promise.resolve(\"winner\"),\n  Promise.resolve(\"later\")\n]).then(v => console.log(v));",
                    "options": ["a", "winner", "later", "AggregateError"],
                    "answer": 1,
                    "explanation": "`Promise.any` resolves with the first fulfillment, which is `\"winner\"` (synchronously resolved promises settle in order). It only rejects with AggregateError if all reject."
                },
                {
                    "id": "js-m07-q5", "kind": "concept",
                    "question": "What does passing `{ signal: AbortSignal.timeout(5000) }` to `fetch(url, options)` do?",
                    "options": ["Aborts the request after 5 seconds and makes `fetch` reject with the signal's timeout reason, cancelling the underlying request", "Retries the fetch up to 5 times", "Caches the response for 5 seconds", "Converts the fetch into a synchronous call"],
                    "answer": 0,
                    "explanation": "`AbortSignal.timeout(ms)` returns a signal that aborts after `ms`. Passing it to `fetch` cancels the underlying network request and rejects the promise with a timeout abort reason."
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
            "body_md": r"""### 1. ESM vs CommonJS: Static Graphs, Live Bindings & Tree-Shaking

Modern JavaScript has two module systems:

- **ES Modules (ESM)** — `import` / `export`, static syntax analyzed **before** execution. Browsers support it natively via `<script type="module">`; Node enables it with `.mjs` or `"type": "module"` in `package.json`. Imports are **read-only live bindings** (the imported variable reflects later updates from the exporter), and imports are hoisted (executed before the importing module's body).
- **CommonJS (CJS)** — `require()` / `module.exports` / `exports`, Node's legacy dynamic system. Imports are evaluated at call time and receive a **snapshot copy** of the exported value; `require` can appear inside `if` blocks and with computed strings.

```text
ESM static graph (bundler sees this BEFORE running)      CJS dynamic graph (resolved at runtime)
main.js                                                  main.js
  ├─ import { a, b } from "./math.js"                      ├─ const m = require("./math.js")
  │     └─ math.js: export const a = 1;                    │     └─ module.exports = { a, b, c }
  │                 export const b = 2;                    ├─ if (flag) require("./extra")
  │                 export const unused = 3;  ✂ dropped     └─ require(`./locale/${lang}`)  ← opaque
  └─ import "./styles.css" (side effect)
                                                         Can only analyze top-level literal requires!
Tree-shaker: drops `unused` & its dependencies            Cannot know computed requires statically
```

```javascript
// math.mjs
export const PI = 3.14159;
export function add(a, b) { return a + b; }
export default function multiply(a, b) { return a * b; }

// app.mjs
import multiply, { add, PI } from "./math.mjs";
import * as math from "./math.mjs";
console.log(add(2, 3), multiply(2, 3), math.PI);   // Output: 5 6 3.14159
```

Live bindings vs CJS snapshots are a classic interview trap:

```javascript
// counter.mjs
export let count = 0;
export function increment() { count++; }

// main.mjs
import { count, increment } from "./counter.mjs";
increment();
console.log(count);        // Output: 1  (live binding updates!)

// counter.cjs
let count = 0;
module.exports = { count, inc() { count++; } };
// main.cjs
const c = require("./counter.cjs");
c.inc();
console.log(c.count);      // Output: 0  (snapshot copied at require time)
```

**Dynamic `import()`** returns a Promise and works in both ESM and CJS for lazy loading (route splitting, heavy chart libraries, locale files):

```javascript
async function openCharts() {
  const { renderChart } = await import("./charts.mjs");
  return renderChart;
}
console.log(typeof openCharts);   // Output: function
```

**ESM gotchas:** `__dirname`, `__filename`, and `require` are not defined in ESM. Use `import.meta.url`, `import.meta.dirname`, `import.meta.filename` (Node 20.11+), or:

```javascript
import { fileURLToPath } from "node:url";
import path from "node:path";
const dir = path.dirname(fileURLToPath(import.meta.url));
```

> **Famous Trap + Official Fix**
> Copying a CJS snippet into an ESM project throws `ReferenceError: require is not defined` or `__dirname is not defined in ES module scope`; conversely, using `require()` in `"type": "module"` fails. **Official Fix:** stay consistent — in ESM use `import`, `createRequire(import.meta.url)` when a dependency is CJS-only, `import.meta.dirname`/`fileURLToPath(import.meta.url)` instead of `__dirname`, and dynamic `await import()` for lazy/conditional loading.

| Feature | ESM (`import`/`export`) | CommonJS (`require`/`module.exports`) |
|---|---|---|
| Analysis | Static, before execution | Dynamic at `require()` call time |
| Tree-shaking | Supported by Vite/Rollup/esbuild | Poor |
| Bindings | Live, read-only imports | Snapshot copy via `module.exports` |
| Top-level `await` | Supported | Not supported |
| Strict mode | Always strict | Opt-in (`"use strict"`) |
| File detection | `.mjs` or `"type": "module"` | `.cjs` or default `"type": "commonjs"` |
| Node globals | `import.meta`, no `__dirname`/`require` | `__dirname`, `__filename`, `require`, `module`, `exports` |
| Browser natively | Yes (`<script type="module">`) | No (needs bundler) |

### 2. JSON Deep Dive: `JSON.stringify`, Replacers, Revivers & Edge Cases

`JSON` is a **text serialization format**, not a JavaScript object copier. Valid JSON has only objects (string keys, double quotes), arrays, strings, finite numbers, booleans, and `null`. `undefined`, functions, `Symbol`, `BigInt`, `NaN`/`Infinity` require special handling.

```javascript
const data = {
  name: "Phantom",
  version: 2,
  offline: false,
  meta: null,
  skipped: undefined,
  run: () => {},
  sym: Symbol("x"),
  when: new Date("2026-01-02T03:04:05.000Z"),
  tags: ["js", undefined, "esm"],
};

console.log(JSON.stringify(data));
// Output: {"name":"Phantom","version":2,"offline":false,"meta":null,"when":"2026-01-02T03:04:05.000Z","tags":["js",null,"esm"]}
```

Rules:
- Object properties whose values are `undefined`, functions, or symbols are **omitted**.
- Array items with those values become **`null`** (to preserve index positions).
- `NaN` and `Infinity` become **`null`**; `BigInt` throws `TypeError: Do not know how to serialize a BigInt`; circular references throw `TypeError: Converting circular structure to JSON`.
- Objects with a `toJSON()` method (like `Date`) are replaced by its return value before serialization.

```javascript
try { JSON.stringify({ n: 10n }); } catch (e) { console.log(e.name); } // Output: TypeError
const circular = {}; circular.self = circular;
try { JSON.stringify(circular); } catch (e) { console.log(e.name); }      // Output: TypeError
```

**Replacer** (second argument) and **space** (third argument) control output. The replacer can be a function `(key, value) => replacement` (runs on every property, including array elements; `this` is the holder object) or an array of allowed keys. **Reviver** in `JSON.parse(text, (key, value) => ...)` transforms values while parsing — commonly used to revive ISO date strings back into `Date` objects.

```javascript
const safe = JSON.stringify(data, (key, value) => {
  if (key === "run" || key === "sym") return undefined; // drop (already dropped)
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  return value;
}, 2);
console.log(safe.includes('"name"'), safe.split("\n").length > 2); // Output: true true

const raw = '{"id":7,"createdAt":"2026-01-02T03:04:05.000Z","items":[1,2]}';
const revived = JSON.parse(raw, (key, value) =>
  key === "createdAt" ? new Date(value) : value
);
console.log(revived.createdAt instanceof Date, revived.createdAt.getUTCFullYear()); // Output: true 2026

const big = { id: 9007199254740993n };
const bigJson = JSON.stringify(big, (k, v) => (typeof v === "bigint" ? `${v}n` : v));
console.log(bigJson); // Output: {"id":"9007199254740993n"}
```

**Safe parsing** always wraps `JSON.parse` in `try/catch` because API responses, localStorage, and user input can be malformed (`SyntaxError`). `structuredClone` is the right tool for cloning JS values (`Map`, `Set`, `Date`, `Uint8Array`, cycles), while JSON remains the right tool for wire formats and persistence.

| Aspect | `JSON.stringify` / `parse` | `structuredClone` |
|---|---|---|
| Output type | String (wire format) | In-memory deep clone |
| `undefined`/functions | Omitted / null in arrays | Preserved (functions throw DataCloneError) |
| `Map` / `Set` / `Date` | Lost / string | Preserved |
| BigInt | Throws TypeError | Preserved |
| Circular references | Throws TypeError | Preserved |
| Custom transformation | Replacer / reviver / `toJSON` | `transfer` list for ArrayBuffers |

> **Famous Trap + Official Fix**
> `JSON.parse(localStorage.getItem("prefs") || "{}")` crashes the whole app when storage holds corrupt JSON, and `JSON.stringify(obj)` silently loses `Date` types, `Map`s, and `undefined` flags — restoring a `Date` from an API gives a string like `"2026-01-02T03:04:05.000Z"` and `date.getFullYear()` then throws. **Official Fix:** wrap every `JSON.parse` in `try/catch` with a fallback, and use a reviver to rehydrate typed fields (`key === "createdAt" ? new Date(v) : v`). For internal state snapshots prefer `structuredClone`, and serialize `Map` as `Object.fromEntries(map)` or an entry array explicitly.

### 3. Binary Data & Text: `ArrayBuffer`, `Uint8Array`, `TextEncoder`/`TextDecoder`

JavaScript strings are UTF-16 in memory; binary data uses **`ArrayBuffer`** (raw bytes) and **typed array views** (`Uint8Array`, `Int32Array`, `Float64Array`, `DataView`). A view shares the same underlying buffer with no copy — changing the view changes the buffer.

```text
const text = "Phantom ⚡"
      │
      ▼  new TextEncoder().encode(text)   (UTF-8 bytes)
┌─────────────────────────────────────────────────────────────┐
│ Uint8Array [ 80 104 97 110 116 111 109 32 226 154 161 ]     │  length 11
│              P  h   a   n   t   o   m   space  ⚡ (3 bytes)  │
└─────────────────────────────────────────────────────────────┘
      │  new TextDecoder().decode(bytes)  (back to string)
      ▼
"Phantom ⚡"
```

```javascript
const encoder = new TextEncoder();
const decoder = new TextDecoder();
const bytes = encoder.encode("Phantom ⚡");
console.log(bytes instanceof Uint8Array, bytes.length);            // Output: true 11
console.log([...bytes].map(b => b.toString(16).padStart(2, "0")).join(" "));
// Output: 50 68 61 6e 74 6f 6d 20 e2 9a a1
console.log(decoder.decode(bytes));                                // Output: Phantom ⚡

const view = new DataView(bytes.buffer);
console.log(view.getUint8(0), bytes.byteLength, bytes.buffer.byteLength); // Output: 80 11 11
```

Collections: concatenate with `new Uint8Array([...a, ...b])`, slice copies with `.slice()`, subarray creates a zero-copy view (`.subarray()`), and compare bytes. Node's `Buffer` is a `Uint8Array` subclass with extra helpers (`Buffer.from(str, "utf8")`, `.toString("base64")`, `.readUInt32BE(0)`); `ArrayBuffer` + typed arrays work identically in browsers, Node, Deno, and Bun.

```javascript
const buf = Buffer.from("hello", "utf8");
console.log(buf.toString("hex"), buf.toString("base64")); // Output: 68656c6c6f aGVsbG8=
const back = Buffer.from(buf.toString("base64"), "base64");
console.log(back.toString("utf8"));                        // Output: hello

const merged = new Uint8Array([1, 2, 3, 4]);
const copy = merged.slice(1, 3);
merged[1] = 99;
console.log([...copy], [...merged]);                       // Output: [ 2, 3 ] [ 1, 99, 3, 4 ]
const windowView = merged.subarray(1, 3);                  // shares memory!
merged[2] = 77;
console.log([...windowView]);                              // Output: [ 99, 77 ]
```

`Blob` and `File` wrap binary data with a MIME type (`new Blob([bytes], { type: "image/png" })`), and `Response`/`Request`/`fetch` bodies can be read as `arrayBuffer()`, `blob()`, `text()`, or streamed. Base64 via `btoa`/`atob` is Latin-1 only — convert UTF-8 with `TextEncoder` first, or use `Buffer.from(text, "utf8").toString("base64")` in Node.

### 4. Web-Standard Runtime APIs & Full-Stack Connection

Modern JS runtimes share a large set of Web-standard globals so the same code runs in browser and Node: `URL`, `URLSearchParams`, `TextEncoder`/`TextDecoder`, `Blob`, `Headers`/`Request`/`Response`/`fetch`, `AbortController`, `crypto`, `atob`/`btoa`, `structuredClone`, `queueMicrotask`, `console`, `setTimeout`. Node adds `process`, `Buffer`, `node:fs`, `node:path`, `node:os`, `node:http`, and `node:crypto`.

```javascript
const u = new URL("http://127.0.0.1:4317/api/curriculum?lang=python&page=1");
console.log(u.pathname, u.hostname, u.port);           // Output: /api/curriculum 127.0.0.1 4317
u.searchParams.set("lang", "javascript");
u.searchParams.append("tag", "es2024");
u.searchParams.set("search", "a&b=c d");
console.log(u.toString());
// Output: http://127.0.0.1:4317/api/curriculum?lang=javascript&page=1&tag=es2024&search=a%26b%3Dc+d
console.log(u.searchParams.get("search"), u.searchParams.getAll("tag")); // Output: a&b=c d [ 'es2024' ]

const resolved = new URL("../assets/logo.png", "https://phantom.dev/app/v2/index.html");
console.log(resolved.href);                            // Output: https://phantom.dev/app/assets/logo.png

const id = crypto.randomUUID();
console.log(/^[0-9a-f-]{36}$/.test(id));               // Output: true
```

**Why `URL` + `URLSearchParams` instead of string concatenation:** automatic percent-encoding of spaces, `&`, `=`, `?`, `#`, and Unicode prevents query injection and broken links; `.pathname`, `.hostname`, `.origin`, `.hash`, and relative resolution (`new URL(path, base)`) are parsed by a standards-compliant implementation. Never build query strings with `'?q=' + query` when values come from users.

| Global API | Browser | Node.js | Common full-stack use |
|---|---|---|---|
| `fetch`, `Request`, `Response`, `Headers` | Yes | Yes (Node 18+) | Shared API client/server adapters |
| `URL`, `URLSearchParams` | Yes | Yes | Building API URLs, parsing redirects |
| `crypto.randomUUID`, `crypto.subtle` | Yes (secure context) | Yes (`globalThis.crypto`) | IDs, hashing, HMAC signing |
| `TextEncoder` / `TextDecoder` | Yes | Yes | UTF-8 encoding for hashing/streams |
| `Blob`, `File`, `FormData` | Yes | Yes (Node 20+) | Uploads, multipart forms |
| `structuredClone` | Yes | Yes | Deep-cloning state/messages |
| `Buffer`, `process`, `node:*` | No | Yes | Files, env vars, CLI, server internals |

**Full-Stack Connection: Node ESM server module pattern.**

```javascript
// server.mjs — run with: node server.mjs
import http from "node:http";
import { readFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);
  if (url.pathname === "/health") {
    res.writeHead(200, { "content-type": "application/json" });
    res.end(JSON.stringify({ ok: true, requestId: randomUUID(), at: new Date().toISOString() }));
    return;
  }
  try {
    const file = await readFile(new URL("./data.json", import.meta.url), "utf8");
    res.writeHead(200, { "content-type": "application/json" });
    res.end(JSON.stringify(JSON.parse(file)));
  } catch (err) {
    res.writeHead(500, { "content-type": "application/json" });
    res.end(JSON.stringify({ error: "read_failed", detail: err.message }));
  }
});
console.log(`listening on ${server.address()?.port ?? "node server.mjs"}`);
```

Frontend bundlers (Vite) use **static ESM imports** to tree-shake, code-split routes with dynamic `import()`, and pre-bundle dependencies; sharing types/schemas and validation code across client and server works best when modules rely only on web-standard APIs and avoid top-level Node built-ins. Use `import.meta.env` (Vite) for build-time flags and `process.env` (Node) for runtime secrets — never bake secrets into client bundles. For large binary uploads, stream `Uint8Array` chunks with backpressure instead of `JSON.stringify`-ing base64 (which inflates payloads by ~33%); encode UTF-8 with `TextEncoder` and persist binary with typed arrays or `Blob` URLs.
""",
            "builtins": [
                {"name": "ESM import / export", "signature": "import { x } from \"./mod.js\"; export default fn;", "summary": "Static module syntax with live bindings and bundler tree-shaking."},
                {"name": "Dynamic import()", "signature": "const mod = await import(\"./heavy.js\");", "summary": "Lazy runtime module loading returning a Promise; enables code splitting."},
                {"name": "import.meta", "signature": "import.meta.url / import.meta.dirname", "summary": "ESM-only metadata (module URL, directory, filename, env in Vite)."},
                {"name": "JSON.stringify / JSON.parse", "signature": "JSON.stringify(obj, replacer, 2); JSON.parse(text, reviver)", "summary": "Serialize/deserialize JSON with custom replacer/reviver hooks and pretty spacing."},
                {"name": "URL / URLSearchParams", "signature": "new URL('/api/files?limit=50', 'http://127.0.0.1:4317')", "summary": "Standards-compliant URL parsing, relative resolution and query encoding."},
                {"name": "TextEncoder / TextDecoder", "signature": "new TextEncoder().encode(\"P5R\")", "summary": "UTF-8 encode/decode between strings and Uint8Array identical in browser and Node."},
                {"name": "Uint8Array / ArrayBuffer / DataView", "signature": "new Uint8Array(buffer)", "summary": "Typed-array binary buffers with endian-aware DataView access and zero-copy subarray views."},
                {"name": "crypto.randomUUID / subtle", "signature": "crypto.randomUUID()", "summary": "Web Crypto global for UUIDs, random bytes, hashing and HMAC in browser and Node."},
                {"name": "Buffer (Node)", "signature": "Buffer.from(str, \"utf8\").toString(\"base64\")", "summary": "Node Uint8Array subclass with hex/base64/utf8 conversion helpers."},
                {"name": "node:fs/promises & node:path", "signature": "await readFile(new URL('./data.json', import.meta.url), 'utf8')", "summary": "Node async filesystem and path utilities for server/runtime code."}
            ],
            "starter": r"""const u = new URL("http://127.0.0.1:4317/api/curriculum");
u.searchParams.set("limit", "10");
u.searchParams.set("lang", "python");
u.searchParams.set("q", "a&b=c d");
console.log("URL:", u.toString());
console.log("Parsed:", u.hostname, u.port, u.pathname, "| q =", u.searchParams.get("q"));

const bytes = new TextEncoder().encode("PHANTOM⚡");
console.log("UTF-8 length:", bytes.length, "| hex:", [...bytes].slice(0, 8).map(b => b.toString(16).padStart(2, "0")).join(" "));
console.log("Decoded:", new TextDecoder().decode(bytes));

const payload = { id: 7, name: "Phantom", skipped: undefined, run: () => {}, tags: ["js", undefined, "esm"] };
console.log("JSON:", JSON.stringify(payload));
const revived = JSON.parse('{"id":7,"createdAt":"2026-01-02T03:04:05.000Z"}', (k, v) =>
  k === "createdAt" ? new Date(v) : v
);
console.log("Revived Date:", revived.createdAt instanceof Date, revived.createdAt.toISOString());

const big = JSON.stringify({ n: 10n }, (k, v) => (typeof v === "bigint" ? v.toString() + "n" : v));
console.log("BigInt replacer:", big);
console.log("randomUUID shape:", /^[0-9a-f-]{36}$/.test(crypto.randomUUID()));
""",
            "quiz": [
                {
                    "id": "js-m08-q1", "kind": "concept",
                    "question": "Why can Vite/Rollup/esbuild tree-shake unused code from ES Modules (`import`/`export`) better than CommonJS (`require`)?",
                    "options": ["ESM imports/exports are static syntax analyzable at build time before running any code", "CommonJS cannot export functions", "ESM compresses strings", "Node forbids tree-shaking CJS"],
                    "answer": 0,
                    "explanation": "`require(dynamicVar)` can resolve at runtime, whereas ESM `import`/`export` bindings are statically declared and can be analyzed without executing the module."
                },
                {
                    "id": "js-m08-q2", "kind": "predict",
                    "question": "What does `JSON.stringify({ a: 1, b: undefined, c: () => {}, d: [undefined] })` output?",
                    "options": ["{\"a\":1,\"b\":null,\"c\":null,\"d\":[null]}", "{\"a\":1,\"d\":[null]}", "{\"a\":1}", "Throws TypeError"],
                    "answer": 1,
                    "explanation": "Object keys with `undefined` or function values are omitted; array items with `undefined` become `null` to preserve indices, so `d` stays `[null]`."
                },
                {
                    "id": "js-m08-q3", "kind": "bug",
                    "question": "An ESM Node script uses `const data = require(\"./data.json\")` and `path.join(__dirname, \"data.json\")`; it crashes with `ReferenceError: require is not defined`. What is the correct ESM fix?",
                    "options": ["Rename the file to .js and keep require", "Use `import { readFileSync } from \"node:fs\"` / `createRequire(import.meta.url)` and derive the directory from `import.meta.dirname` or `fileURLToPath(import.meta.url)`", "Remove `\"type\": \"module\"` from package.json and keep ESM syntax", "Use `eval(\"require\")`"],
                    "answer": 1,
                    "explanation": "ESM does not define `require`, `__dirname`, or `__filename`. Use ESM imports, `createRequire(import.meta.url)` for CJS-only packages, and `import.meta.dirname`/`fileURLToPath(import.meta.url)` for paths."
                },
                {
                    "id": "js-m08-q4", "kind": "concept",
                    "question": "Why prefer `URLSearchParams` over manual `'?q=' + query` concatenation?",
                    "options": ["It automatically percent-encodes spaces, `&`, `=`, and Unicode so parameters cannot break or inject into the query string", "It is shorter to type", "Browsers reject concatenated strings", "It caches responses"],
                    "answer": 0,
                    "explanation": "`URLSearchParams` safely escapes reserved characters and encodes each key/value pair, preventing malformed URLs and parameter injection."
                },
                {
                    "id": "js-m08-q5", "kind": "predict",
                    "question": "What does this print?",
                    "code": "const bytes = new TextEncoder().encode(\"A⚡\");\nconsole.log(bytes.length, [...bytes][0], bytes[1].toString(16));",
                    "options": ["2 65 26", "4 65 e2", "3 65 26", "4 65 9a"],
                    "answer": 1,
                    "explanation": "UTF-8 encodes ASCII `A` in 1 byte (`65`) and `⚡` (U+26A1) in 3 bytes starting with `e2`, so total length is 4 and `bytes[1]` is `0xe2` (`\"e2\"` in hex)."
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
            "body_md": r"""### 1. `Proxy` & `Reflect`: Intercepting Object Operations

A `Proxy` wraps a **target** object with a **handler** whose trap functions intercept fundamental operations: `get`, `set`, `has` (`in`), `deleteProperty`, `ownKeys`, `getOwnPropertyDescriptor`, `defineProperty`, `apply` (function calls), `construct` (`new`), and more. `Reflect` exposes the default implementations of those same internal operations as plain functions, returning correct booleans/results so traps can forward behavior safely.

```text
Consumer code                         Proxy wrapper                    Target object
─────────────                         ─────────────                    ─────────────
state.xp            ──── get ────►  handler.get(t, k, receiver) ──► Reflect.get(t, k, r)
                                       │ track dependency              { xp: 0 }
state.xp = 150      ──── set ────►  handler.set(t, k, v, receiver) ─► Reflect.set(t, k, v, r)
                                       │ trigger watchers              returns true/false
"xp" in state       ──── has ────►  handler.has(t, k)            ─► Reflect.has(t, k)
delete state.xp     ──── delete ──►  handler.deleteProperty(t, k) ─► Reflect.deleteProperty(t, k)

Every trap receives the target first, and MUST obey engine invariants.
```

```javascript
const target = { hp: 50, mp: 10 };
const log = [];

const tracked = new Proxy(target, {
  get(t, prop, receiver) {
    log.push(`get:${String(prop)}`);
    return Reflect.get(t, prop, receiver);
  },
  set(t, prop, value, receiver) {
    log.push(`set:${String(prop)}=${value}`);
    return Reflect.set(t, prop, value, receiver);   // must return boolean
  },
  has(t, prop) {
    log.push(`has:${String(prop)}`);
    return Reflect.has(t, prop);
  },
  deleteProperty(t, prop) {
    log.push(`delete:${String(prop)}`);
    return Reflect.deleteProperty(t, prop);
  },
});

console.log(tracked.hp);            // Output: 50
tracked.hp = 80;
console.log("mp" in tracked);       // Output: true
delete tracked.mp;
console.log(log.join(" | "));
// Output: get:hp | set:hp=80 | has:mp | delete:mp
console.log(target);                // Output: { hp: 80 }
```

**Why `Reflect` instead of `t[prop]` or direct assignment?** `Reflect.get(t, prop, receiver)` preserves accessor (`get`/`set`) semantics and passes the correct `receiver` (the proxy); `Reflect.set` returns the exact boolean the `set` trap must return; `Reflect.deleteProperty` returns whether deletion succeeded. Using plain `t[prop] = value` inside a `set` trap returns the assigned value (truthy) even when the property is non-writable, hiding failures.

Function proxies handle `apply` and `construct` too — the foundation of callable libraries like logging wrappers, memoizers, and `Immer` draft producers:

```javascript
function createCallCounter(fn) {
  let calls = 0;
  const proxy = new Proxy(fn, {
    apply(target, thisArg, args) {
      calls++;
      return Reflect.apply(target, thisArg, args);
    },
    get(target, prop, receiver) {
      if (prop === "calls") return calls;
      return Reflect.get(target, prop, receiver);
    },
  });
  return proxy;
}
const sum = createCallCounter((a, b) => a + b);
console.log(sum(2, 3), sum(10, 5), sum.calls); // Output: 5 15 2
```

> **Famous Trap + Official Fix**
> Writing `set(t, k, v) { t[k] = v; }` without `return true` actually returns `undefined` (falsy), so in **strict mode** assigning to the proxy throws `TypeError: 'set' on proxy: trap returned falsish for property '...'`. And filtering `ownKeys` inconsistently (e.g., hiding a non-configurable property) throws a `TypeError` invariant violation. **Official Fix:** always return `Reflect.set(...)` / `Reflect.deleteProperty(...)` / `Reflect.defineProperty(...)` from boolean traps, forward unknown operations with `Reflect`, and keep trap results consistent with the target's own descriptors (or use `Proxy.revocable` for temporary access wrappers).

### 2. Traps, Invariants, Validation & Building a Tiny Reactive Wrapper

Proxy invariants exist so proxies cannot lie about non-configurable, non-writable properties (for example, a `get` trap must return the real value of a non-configurable read-only property, and `ownKeys` cannot omit non-configurable own keys). Within those limits, traps enable validation, defaults, logging, access control, and reactivity.

```javascript
const schema = { age: v => Number.isInteger(v) && v >= 0, name: v => typeof v === "string" && v.length > 0 };

function validated(obj) {
  return new Proxy(obj, {
    set(target, prop, value, receiver) {
      if (schema[prop] && !schema[prop](value)) {
        throw new TypeError(`Invalid ${String(prop)}: ${JSON.stringify(value)}`);
      }
      return Reflect.set(target, prop, value, receiver);
    },
  });
}

const user = validated({ name: "Ada", age: 30 });
user.age = 31;
console.log(user.age);                       // Output: 31
try {
  user.age = -5;
} catch (err) {
  console.log(err.name, err.message);        // Output: TypeError Invalid age: -5
}
try {
  user.name = "";
} catch (err) {
  console.log(err.name);                     // Output: TypeError
}
```

**`Proxy.revocable(target, handler)`** returns `{ proxy, revoke }`; after `revoke()`, every operation on the proxy throws `TypeError`, which is useful for handing out temporary capabilities (e.g., a resource token invalidated after a request completes).

```javascript
const { proxy, revoke } = Proxy.revocable({ secret: "ok" }, {});
console.log(proxy.secret);                   // Output: ok
revoke();
try {
  proxy.secret;
} catch (err) {
  console.log(err.name);                     // Output: TypeError
}
```

**Performance & caveats:** proxies add indirection on every intercepted operation. Avoid them in tight numeric loops, and avoid proxying built-ins with internal slots (e.g., `new Proxy(new Map(), ...)` breaks `.get` unless methods are bound to the target because `this` is the proxy). Libraries like Vue 3 and MobX proxy plain objects/arrays and rely on `Reflect.get`/`Reflect.set` plus dependency `Map`/`Set` tracking; Immer proxies drafts and records patches. Note that proxies are **shallow** — nested objects are only tracked if each nested object is wrapped lazily on `get` (which is why reactive libraries wrap children on access).

**Mini reactive wrapper (foundation for Module 10):**

```javascript
function reactive(obj, onChange) {
  return new Proxy(obj, {
    set(target, prop, value, receiver) {
      const previous = target[prop];
      const ok = Reflect.set(target, prop, value, receiver);
      if (ok && !Object.is(previous, value)) onChange(String(prop), previous, value);
      return ok;
    },
    deleteProperty(target, prop) {
      const had = Object.hasOwn(target, prop);
      const prev = target[prop];
      const ok = Reflect.deleteProperty(target, prop);
      if (ok && had) onChange(String(prop), prev, undefined);
      return ok;
    },
  });
}

const state = reactive({ xp: 0 }, (k, prev, next) => console.log(`[reactive] ${k}: ${prev} -> ${next}`));
state.xp = 150;   // Output: [reactive] xp: 0 -> 150
state.xp = 150;   // no output (Object.is equality skips no-op writes)
state.xp = 300;   // Output: [reactive] xp: 150 -> 300
```

### 3. Error Subclasses, `cause` Chaining & `AggregateError`

JavaScript has built-in error types: `Error`, `TypeError`, `RangeError`, `SyntaxError`, `ReferenceError`, `URIError`, `EvalError`, and `AggregateError` (holds `.errors`). Production code should `throw` **Error instances** (never raw strings — they have no stack and break `.catch` tooling), extend `Error` for domain errors, and preserve the original cause with `new Error(message, { cause })` (ES2022).

```text
async fetchProfile(userId)
   │
   ├─ fetch() rejects ──► TypeError: fetch failed
   │                         ▲ cause
   ├─ catch (err) and throw new ProfileError("Could not load profile", { cause: err })
   │
   └─ caller catches err:
        err.name   = "ProfileError"
        err.message = "Could not load profile"
        err.cause  = TypeError: fetch failed   ──► .cause.cause ... root stack preserved
```

```javascript
class AppError extends Error {
  constructor(message, { code = "E_APP", status = 500, cause } = {}) {
    super(message, cause ? { cause } : undefined);
    this.name = new.target.name;        // respects subclasses
    this.code = code;
    this.status = status;
  }
  toJSON() {
    return { name: this.name, code: this.code, status: this.status, message: this.message,
             cause: this.cause instanceof Error ? `${this.cause.name}: ${this.cause.message}` : this.cause };
  }
}

class ValidationError extends AppError {
  constructor(message, details, options) {
    super(message, { code: "E_VALIDATION", status: 400, ...options });
    this.details = details;
  }
}

function parseConfig(raw) {
  try {
    return JSON.parse(raw);
  } catch (err) {
    throw new ValidationError("Config is not valid JSON", { inputLength: raw.length }, { cause: err });
  }
}

try {
  parseConfig("{ bad json");
} catch (err) {
  console.log(err instanceof ValidationError, err instanceof AppError, err instanceof Error); // Output: true true true
  console.log(err.name, err.code, err.status);         // Output: ValidationError E_VALIDATION 400
  console.log(err.cause.name);                         // Output: SyntaxError
  console.log(err.toJSON().cause);                     // Output: SyntaxError: Expected property name or '}' in JSON at position 2 (line 1 column 3)  (message text engine-specific)
}
```

`AggregateError` is thrown by `Promise.any` when all inputs reject, and you can throw it yourself for bulk validation:

```javascript
try {
  throw new AggregateError([new Error("row 2 invalid"), new Error("row 5 invalid")], "3 rows failed validation");
} catch (err) {
  console.log(err instanceof AggregateError, err.errors.length, err.errors.map(e => e.message).join("; "));
} // Output: true 2 row 2 invalid; row 5 invalid
```

**Best practices:**
- Always pass `{ cause: err }` when wrapping; never discard the root error (`throw new Error(err.message)` loses the stack).
- Rethrow unchanged (`throw err`) when adding no context; avoid `catch` blocks that swallow errors silently.
- Use `try { ... } catch { ... }` without a binding when you don't need the error, but log it somewhere.
- `err.stack` is non-standard format across engines; log structured fields (`name`, `message`, `code`, `cause`) instead of parsing stacks in application logic.
- In Node, `Error.captureStackTrace(err, fn)` (V8) hides internal frames; modern `Error` already captures stack lazily.

> **Famous Trap + Official Fix**
> Re-throwing `throw new Error("Request failed")` inside a `catch` destroys the original error, making debugging impossible; and returning `{ error: err.stack }` to API clients leaks file paths and internals. **Official Fix:** chain with `new ApiError("Request failed", { cause: err, status: 502 })`, log the full cause chain server-side, and serialize only safe fields (`code`, `message`, request ID) in HTTP responses — never stack traces in production.

### 4. Full-Stack / Frontend Connection: API Error Boundaries & Observability

**Backend:** wrap handler logic in a normalized error pipeline. Known `AppError` subclasses map to HTTP status and JSON bodies; unknown errors become `500` with a generic message and a logged cause chain.

```javascript
function errorResponse(err, requestId) {
  const isApp = err instanceof AppError;
  const status = isApp ? err.status : 500;
  const body = {
    error: {
      code: isApp ? err.code : "E_INTERNAL",
      message: isApp ? err.message : "Internal server error",
      requestId,
      ...(err instanceof ValidationError ? { details: err.details } : {}),
    },
  };
  const logLine = {
    level: status >= 500 ? "error" : "warn",
    requestId,
    name: err.name,
    message: err.message,
    cause: err.cause?.message,
    stack: err.stack,
  };
  return { status, body, logLine };
}

try {
  parseConfig("{ bad json");
} catch (err) {
  const res = errorResponse(err, "req-123");
  console.log(res.status, JSON.stringify(res.body));
  // Output: 400 {"error":{"code":"E_VALIDATION","message":"Config is not valid JSON","requestId":"req-123","details":{"inputLength":10}}}
  console.log(res.logLine.cause);              // Output: SyntaxError: ... (root cause preserved for logs)
}
```

**Frontend:**
- **Error boundaries** (React) catch render errors from descendants; async event handler errors must be caught manually and stored in state to display a toast/fallback.
- **Global listeners** (`window.onerror`, `unhandledrejection`) report unexpected failures; normalize everything into `{ code, message, cause }` before sending to telemetry.
- **Proxy-based form state** validates on `set` and surfaces field errors without mutating invalid state; **Proxy-based API clients** can log timing/retries transparently.
- **Error taxonomy shared with backend:** the same `code` strings (`E_VALIDATION`, `E_AUTH`, `E_RATE_LIMIT`, `E_INTERNAL`) let the UI decide retry vs login redirect vs friendly message instead of string-matching messages.

| Failure source | Error shape | UI / API response strategy |
|---|---|---|
| Invalid user input | `ValidationError` (400, details) | Inline field messages; no retry |
| Auth expired | `AppError` code `E_AUTH` (401) | Redirect to login / refresh token once |
| Rate limited | `AppError` code `E_RATE_LIMIT` (429) | Backoff + retry with `Retry-After` |
| Upstream/network | `AppError` wrapping `TypeError` via `cause` (502/503) | Retry with timeout, show offline state |
| Programmer bug | Unknown `TypeError`/`ReferenceError` (500) | Generic message + requestId; alert on logs |
| Multiple failures | `AggregateError.errors` | Surface per-row/per-task results |

**Observability tip:** include `cause` chains in structured logs (server) and error reports (client), and add a `requestId`/`traceId` to both logs and API responses so a user screenshot maps to the exact root cause. Avoid logging secrets or full request bodies; redact tokens/PII before emitting logs. That completes the metaprogramming toolkit: `Proxy` + `Reflect` lets frameworks observe reads/writes, and structured errors let full-stack apps trace failures across module, async, and network boundaries without losing the root cause.
""",
            "builtins": [
                {"name": "new Proxy(target, handler)", "signature": "new Proxy(obj, { get(t, k, r) { ... }, set(t, k, v, r) { ... } })", "summary": "Wraps an object/function and intercepts property access, assignment, deletion, enumeration, calls and construction."},
                {"name": "Proxy.revocable(target, handler)", "signature": "const { proxy, revoke } = Proxy.revocable(obj, {});", "summary": "Creates a proxy whose access can be revoked later, after which all operations throw TypeError."},
                {"name": "Reflect.get / set", "signature": "Reflect.set(target, prop, value, receiver)", "summary": "Default internal operations returning correct values/booleans while preserving receiver and accessor semantics."},
                {"name": "Reflect.has / deleteProperty / ownKeys", "signature": "Reflect.deleteProperty(t, k)", "summary": "Reflect counterparts of `in`, `delete`, and `Object.keys` used to forward traps safely."},
                {"name": "Reflect.apply / construct", "signature": "Reflect.apply(fn, thisArg, args)", "summary": "Invoke or construct a function from inside apply/construct traps."},
                {"name": "Error(message, { cause })", "signature": "new Error(\"sync failed\", { cause: err })", "summary": "ES2022 structured error chaining preserving the original cause and stack."},
                {"name": "AggregateError(errors, message)", "signature": "new AggregateError([e1, e2], \"multiple failures\")", "summary": "Groups multiple errors in `.errors`; thrown by Promise.any when all reject."},
                {"name": "class ... extends Error", "signature": "class AppError extends Error { constructor(m, o) { super(m, o); this.name = new.target.name; } }", "summary": "Custom error subclasses that keep instanceof checks and add domain metadata."},
                {"name": "Object.hasOwn / Object.is", "signature": "Object.hasOwn(obj, key); Object.is(a, b)", "summary": "Safe own-property test and SameValue equality (NaN equal, +/-0 distinct) used in traps."}
            ],
            "starter": r"""function reactive(obj, onChange) {
  return new Proxy(obj, {
    set(target, prop, value, receiver) {
      const prev = target[prop];
      const ok = Reflect.set(target, prop, value, receiver);
      if (ok && !Object.is(prev, value)) onChange(String(prop), prev, value);
      return ok;
    },
    deleteProperty(target, prop) {
      const had = Object.hasOwn(target, prop);
      const prev = target[prop];
      const ok = Reflect.deleteProperty(target, prop);
      if (ok && had) onChange(String(prop), prev, undefined);
      return ok;
    },
  });
}

const events = [];
const state = reactive({ xp: 0, mp: 10 }, (k, prev, next) => events.push(`${k}:${prev}->${next}`));
state.xp = 150;
state.xp = 150;
state.xp = 300;
delete state.mp;
console.log("reactive events:", events.join(", "));
console.log("target state:", JSON.stringify(state));

const sum = new Proxy((a, b) => a + b, {
  apply(fn, thisArg, args) {
    return Reflect.apply(fn, thisArg, args) * 10;
  },
});
console.log("proxied apply:", sum(2, 3));

const { proxy, revoke } = Proxy.revocable({ secret: "ok" }, {});
console.log("before revoke:", proxy.secret);
revoke();
try { proxy.secret; } catch (err) { console.log("after revoke:", err.name); }

class AppError extends Error {
  constructor(message, { code = "E_APP", status = 500, cause } = {}) {
    super(message, cause ? { cause } : undefined);
    this.name = new.target.name;
    this.code = code;
    this.status = status;
  }
}
class ValidationError extends AppError {
  constructor(message, details, options) {
    super(message, { code: "E_VALIDATION", status: 400, ...options });
    this.details = details;
  }
}

try {
  try {
    JSON.parse("{ bad json");
  } catch (err) {
    throw new ValidationError("Config is not valid JSON", { inputLength: 10 }, { cause: err });
  }
} catch (err) {
  console.log("error chain:", err instanceof ValidationError, err instanceof AppError, err instanceof Error);
  console.log("error meta:", err.name, err.code, err.status, "| cause:", err.cause.name);
}

try {
  throw new AggregateError([new Error("row 2 invalid"), new Error("row 5 invalid")], "2 rows failed");
} catch (err) {
  console.log("aggregate:", err instanceof AggregateError, err.errors.map(e => e.message).join("; "));
}
""",
            "quiz": [
                {
                    "id": "js-m09-q1", "kind": "concept",
                    "question": "How does Vue 3's reactivity system automatically detect `state.count++`?",
                    "options": ["Polling every 16ms", "Wrapping objects in an ES `Proxy` with `get`/`set` traps that track subscribers and trigger updates", "Modifying V8 bytecode", "Using `eval` on every render"],
                    "answer": 1,
                    "explanation": "`Proxy` intercepts reads (`get` collects active effect dependencies) and writes (`set` triggers subscribers), using `Reflect` to forward default behavior."
                },
                {
                    "id": "js-m09-q2", "kind": "concept",
                    "question": "What is the purpose of `{ cause: err }` in `new Error('DB failed', { cause: err })`?",
                    "options": ["Suppresses the stack trace", "Attaches the original underlying error without losing its stack or message, standardizing error chaining", "Automatically retries the operation", "Logs the error to stderr"],
                    "answer": 1,
                    "explanation": "ES2022 `Error.cause` preserves the root cause across wrapping layers, just like Python's `raise ... from err`."
                },
                {
                    "id": "js-m09-q3", "kind": "bug",
                    "question": "Why can `const p = new Proxy(obj, { set(t, k, v) { t[k] = v; } });` throw `TypeError: 'set' on proxy: trap returned falsish for property 'x'` in strict mode?",
                    "options": ["Because the set trap didn't return `Reflect.set(t, k, v)` (a boolean) — it returned `undefined`", "Because proxies cannot assign properties", "Because strict mode bans Proxy", "Because `t[k] = v` is always undefined"],
                    "answer": 0,
                    "explanation": "A `set` trap must return a boolean (truthy on success). Always `return Reflect.set(target, prop, value, receiver)` to perform the real assignment and satisfy the invariant."
                },
                {
                    "id": "js-m09-q4", "kind": "predict",
                    "question": "What does this print?",
                    "code": "const p = new Proxy({ a: 1 }, {\n  get(t, k, r) { return k === \"a\" ? 99 : Reflect.get(t, k, r); }\n});\nconsole.log(p.a, p.toString === Object.prototype.toString);",
                    "options": ["1 true", "99 true", "99 false", "undefined true"],
                    "answer": 1,
                    "explanation": "The `get` trap returns 99 for `a`; for `toString`, it forwards to `Reflect.get`, which finds `Object.prototype.toString` through the prototype chain and compares equal."
                },
                {
                    "id": "js-m09-q5", "kind": "concept",
                    "question": "Which is the best practice when wrapping an unknown exception in an API error?",
                    "options": ["`throw new Error(err.message)` to keep messages short", "`throw new ApiError('Request failed', { cause: err, status: 502 })` and log the full cause chain server-side while returning only safe fields", "Return `err.stack` in the JSON response", "Throw the original raw string `'failed'`"],
                    "answer": 1,
                    "explanation": "Chaining via `cause` preserves the root stack for logs/debugging, while the public response exposes only safe codes/messages/requestId."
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
            "summary": "Unite closures, `Set`, and automatic dependency tracking to build a real Signals reactive runtime with memos, batching and cleanup.",
            "body_md": r"""### 1. Why Fine-Grained Reactivity Exists

In React, state lives in component snapshots: calling `setState` schedules a **re-render of the whole component function**, then React diffs the virtual DOM to find changes. **Signals** (SolidJS, Preact Signals, Vue refs, Svelte runes, MobX) invert this: each piece of state is an observable node that tracks which computations **read** it, and a write notifies only those computations so they can update the exact DOM node or derived value — no component re-render, no dependency arrays.

```text
                    REACTIVE DEPENDENCY GRAPH (push-pull)
                    ─────────────────────────────────────

         ┌─────────────┐  read during tracking  ┌──────────────────────┐
         │ count signal│◄───────────────────────│ effect #1: renderHUD │
         │ value: 3    │──── notifies ──────────►│ logs "HP = 3"        │
         └──────┬──────┘                        └──────────────────────┘
                │ read during tracking
                ▼
         ┌─────────────────┐   read             ┌──────────────────────┐
         │ doubled (memo)  │◄───────────────────│ effect #2: lowHP     │
         │ computed: 6     │──── notifies ─────►│ logs "LOW!" if < 10  │
         │ subs: {effect2} │                    └──────────────────────┘
         └─────────────────┘

count's subscriber Set = { effect#1, memo(doubled) internal effect }
memo's subscribers     = { effect#2 }

setCount(4) ──► count changes
   ├─► effect#1 re-runs: "HP = 4"
   └─► memo recomputes: 8 ──► effect#2 re-runs (only if value changed!)
```

Key differences from React:

| Aspect | React `useState` + `useEffect` | Signals (Solid/Vue/Preact) |
|---|---|---|
| Update granularity | Component re-render + VDOM diff | Exact computation / DOM node |
| Dependencies | Manual `[count, name]` array | **Automatic** read-time tracking |
| Stale dependency bugs | Missing deps in array | Impossible if code reads reactively |
| Derived values | Recompute during render or `useMemo` | Lazy `computed`/memo with caching |
| Memory model | Immutable snapshots | Mutable cells + subscriber `Set`s |
| Escape hatch | `useRef` for non-rendering state | Plain variables / `untrack` |

The entire magic is built from tools you already learned: **closures** hold signal values and subscriber sets; **`Set`** stores unique effects; a global **`activeEffect`** pointer records who is reading; Module 9's **`Proxy`** can automatically wrap object mutations; and a **batch scheduler** avoids glitches.

### 2. Building the Signal Core: Read, Write & Tracking

Each `createSignal(initial)` returns a `[read, write]` pair closing over one cell (`value`) and a `Set` of subscriber effects. When an effect runs, it becomes `activeEffect`; every `read()` called during that run registers the effect in that signal's `subs` and records the signal in the effect's `deps` so old dependencies can be cleaned up later.

```javascript
let activeEffect = null;
const effectStack = [];

function createSignal(initial) {
  let value = initial;
  const subs = new Set();                       // effects reading this signal

  const read = () => {
    if (activeEffect) {
      subs.add(activeEffect);
      activeEffect.deps.add(subs);              // remember for cleanup
    }
    return value;
  };

  const write = (next) => {
    if (Object.is(next, value)) return;         // skip no-op writes
    value = next;
    batch(() => {                               // scheduler defined below (hoisted fns)
      for (const eff of [...subs]) schedule(eff); // snapshot! effects may unsubscribe
    });
  };

  return [read, write];
}
```

Now the effect runner. It must (1) remove the effect from all previously read signals before re-running (dynamic branches!), (2) set `activeEffect`, and (3) restore the previous value in `finally` so nested effects and thrown errors never corrupt global tracking state.

```javascript
function cleanup(effect) {
  for (const subs of effect.deps) subs.delete(effect);
  effect.deps.clear();
}

function createEffect(fn) {
  const effect = {
    deps: new Set(),
    run() {
      cleanup(effect);
      effectStack.push(effect);
      activeEffect = effect;
      try {
        fn();
      } finally {
        effectStack.pop();
        activeEffect = effectStack.at(-1) ?? null;
      }
    },
  };
  effect.run();                                 // initial run registers dependencies
  return () => cleanup(effect);                 // manual stop handle
}
```

The scheduling layer batches notifications so a single write doesn't synchronously re-enter unrelated effects, and deduplicates pending effects with a `Set`:

```javascript
let batchDepth = 0;
let flushing = false;
const pending = new Set();

function schedule(effect) {
  pending.add(effect);
  if (batchDepth === 0 && !flushing) flush();
}

function batch(fn) {
  batchDepth++;
  try {
    return fn();
  } finally {
    batchDepth--;
    if (batchDepth === 0) flush();
  }
}

function flush() {
  if (flushing) return;
  flushing = true;
  try {
    while (pending.size) {
      const eff = pending.values().next().value; // pop one at a time
      pending.delete(eff);
      eff.run();                                 // dedupes anything queued meanwhile
    }
  } finally {
    flushing = false;
  }
}
```

**Why this order is safe:** `batch` and `schedule` are function declarations (hoisted), and `batchDepth`, `flushing`, `pending` are initialized at module load before any signal is written. The `batch` call defers effect runs until the outermost write finishes, and `pending` (`Set`) deduplicates effects triggered by multiple signals in the same wave. Popping one effect at a time means an effect scheduled by a memo during the same flush stays queued only once instead of running twice.

Let's run the basic loop — note the initial run of the effect plus one run per actual change:

```javascript
const [hp, setHp] = createSignal(80);
createEffect(() => console.log("HUD HP ->", hp()));
// Output: HUD HP -> 80
setHp(100);   // Output: HUD HP -> 100
setHp(100);   // Output: (nothing — Object.is equality skipped)
setHp(45);    // Output: HUD HP -> 45
```

> **Famous Trap + Official Fix**
> Without `cleanup(effect)` before re-running, an effect with a branch (`flag() ? a() : b()`) stays subscribed to **both** `a` and `b` forever: after `flag` turns false, changing `a` still re-runs the effect (wasted work, stale bugs, memory leaks). **Official Fix:** track every signal's subscriber set in `effect.deps` and remove the effect from all of them (and run registered cleanups) before every re-run, as `cleanup()` does above. The same leak occurs in React when effect cleanup is missing for subscriptions, timers, or listeners.

### 3. Computed Signals, Cleanup & the Diamond Glitch Problem

A **computed** (memo) is a read-only signal derived from other signals. It recomputes when its dependencies change, caches its value, and only notifies downstream effects when the new value is **not `Object.is`-equal** to the old one. Build it from the same primitives: an internal effect computes the value and writes it into a hidden signal.

```javascript
function createMemo(fn) {
  let value;
  let initialized = false;
  const [read, write] = createSignal(undefined);

  createEffect(() => {
    const next = fn();                          // tracks dependencies read inside fn
    if (!initialized || !Object.is(next, value)) {
      initialized = true;
      value = next;
      write(next);                              // notifies downstream effects only on change
    }
  });

  return read;
}
```

```javascript
const [count, setCount] = createSignal(3);
const doubled = createMemo(() => count() * 2);
const parity = createMemo(() => (count() % 2 === 0 ? "even" : "odd"));

createEffect(() => console.log(`count=${count()} doubled=${doubled()} (${parity()})`));
// Output: count=3 doubled=6 (odd)
setCount(4);   // Output: count=4 doubled=8 (even)
setCount(6);   // Output: count=6 doubled=12 (even)
```

**The diamond glitch:** with a naive push engine, if `b` and `c` both derive from `a` and an effect reads both `b()` and `c()`, setting `a` runs the memo for `b`, which pushes the effect immediately while `c` is still stale — the effect observes an inconsistent pair (`b` new, `c` old) and then runs a second time. Our batched scheduler above defers the external effect until both memos have recomputed:

```javascript
const [a, setA] = createSignal(1);
const b = createMemo(() => a() * 2);
const c = createMemo(() => a() + 1);
const seen = [];
createEffect(() => seen.push(`${b()},${c()}`));   // Output: seen = [ '2,2' ]
setA(2);
console.log(seen);                                // Output: [ '2,2', '4,3' ]  (one consistent run!)
```

Without batching, `seen` would be `[ '2,2', '4,2', '4,3' ]` — the `'4,2'` intermediate is the glitch. Production engines (Solid, Preact Signals) use push-pull with version counters or topological ordering to guarantee each effect runs once per batch even for complex graphs; our `pending` `Set` + `batch` handles the common cases and demonstrates the core idea.

**Dynamic dependencies + stop handle** prove cleanup works:

```javascript
const [useA, setUseA] = createSignal(true);
const [a, setA] = createSignal("A1");
const [b, setB] = createSignal("B1");

const stop = createEffect(() => console.log("selected:", useA() ? a() : b()));
// Output: selected: A1
setA("A2");     // Output: selected: A2
setUseA(false); // Output: selected: B1
setA("A3");     // Output: (nothing — effect unsubscribed from a)
setB("B2");     // Output: selected: B2
stop();
setB("B3");     // Output: (nothing — effect stopped)
```

For resource cleanup (`setInterval`, WebSocket, `AbortController`) add an `onCleanup(fn)` hook that stores callbacks on the current effect and invokes them inside `cleanup(effect)` before each re-run and on `stop()`. Also expose `untrack(fn)` to read a signal without subscribing (equivalent to React's `useRef` escape or reading a value imperatively in an event handler).

> **Famous Trap + Official Fix**
> Reading a signal inside an `async` callback, `setTimeout`, or event handler **outside** the synchronous tracking window returns the value but does **not** subscribe the effect; and reading inside `if` blocks that later change leaves stale subscriptions unless cleanup runs. **Official Fix:** signal reads that should be reactive must happen synchronously during the effect's tracked execution (or inside a `createMemo`/`computed`), and effects that read `await` results should write into a signal from the async callback so reactive updates flow through tracked reads. Always use `untrack` for intentional non-reactive reads.

### 4. Full-Stack / Frontend Connection: Wiring Signals to the DOM & Boss Exam — JSON Diff Keys

**Browser/DOM binding:** an effect can set `textContent`/attributes directly on specific nodes — updating one text node instead of diffing a tree:

```javascript
const [hp, setHp] = createSignal(80);
const hpValue = createMemo(() => Math.max(0, Math.min(100, hp())));
const status = createMemo(() => (hpValue() === 0 ? "DEAD" : hpValue() < 25 ? "LOW" : "OK"));

// In a real app: const hpEl = document.querySelector("#hp");
createEffect(() => {
  const text = `HP ${hpValue()} [${status()}]`;   // subscribe to both memos
  // hpEl.textContent = text;                     // direct DOM write, no VDOM diff
  console.log("render:", text);
});
// Output: render: HP 80 [OK]
setHp(140); // Output: render: HP 100 [OK]   (clamped memo changed)
setHp(20);  // Output: render: HP 20 [LOW]
setHp(-10); // Output: render: HP 0 [DEAD]
```

**React interop:** bridge a signal into React with `useSyncExternalStore` (subscribe returns an unsubscribe function; snapshot reads the getter). This keeps React and signal-based stores in sync without tearing.

```javascript
// function useSignal(read) {
//   return useSyncExternalStore(subscribeToSignal(read), read, read);
// }
```

**Server/State sync:** the same runtime powers collaborative/real-time clients — WebSocket messages call `set...(serverValue)` inside `batch()`, memos derive UI state, and effects persist only changed slices (`effect(() => save({ hp: hp() }))`). Because updates are fine-grained and synchronous inside `batch`, diffs are minimal and predictable.

**Capstone stretch — JSON Diff Keys (Boss Exam bridge):** use a `Map`/`Set` and recursive comparison to compute changed paths, then drive a signal with the diff. This mirrors how reactive stores patch nested objects:

```javascript
function diffKeys(prev, next, prefix = "") {
  const changed = new Set();
  const keys = new Set([...Object.keys(prev ?? {}), ...Object.keys(next ?? {})]);
  for (const key of keys) {
    const path = prefix ? `${prefix}.${key}` : key;
    const a = prev?.[key];
    const b = next?.[key];
    const bothObjects = a && b && typeof a === "object" && typeof b === "object" && !Array.isArray(a) && !Array.isArray(b);
    if (bothObjects) {
      for (const nested of diffKeys(a, b, path)) changed.add(nested);
    } else if (!Object.is(a, b)) {
      changed.add(path);
    }
  }
  return changed;
}

console.log([...diffKeys(
  { hp: 80, stats: { str: 10, agi: 8 }, tags: ["a"] },
  { hp: 60, stats: { str: 10, agi: 9 }, tags: ["a"] }
)]);
// Output: [ 'hp', 'stats.agi' ]
```

| Signals concept | You implement with | Real-world counterpart |
|---|---|---|
| Signal cell | closure `value` + `subs` `Set` | SolidJS `createSignal`, Vue `ref`, Preact Signals |
| Effect | `activeEffect` stack + `deps` cleanup | Solid `createEffect`, Vue `watchEffect`, MobX `autorun` |
| Computed | internal effect + hidden signal + equality check | Solid `createMemo`, Vue `computed`, Svelte `$derived` |
| Batch | `pending` `Set` + depth counter + flush | Solid `batch`, Vue scheduler queue, Preact `batch` |
| Auto-proxied objects | `Proxy` `get`/`set` + dependency `Map` | Vue 3 `reactive`, MobX `observable` |
| Teardown | cleanup callbacks on re-run/stop | Solid `onCleanup`, Vue `onScopeDispose`, React effect cleanup |

**Boss Exam checklist:** write the 30-line `createSignal`/`createEffect` core from memory; add `createMemo`; make dynamic branching unsubscribe stale signals; demonstrate the diamond glitch disappearing under `batch`; and extend `diffKeys` to arrays/cycles (track seen object pairs in a `WeakMap`) for the JSON diff challenge. You now understand the machinery behind modern UI frameworks from first principles.
""",
            "builtins": [
                {"name": "createSignal / createMemo / createEffect", "signature": "const [val, setVal] = createSignal(0);", "summary": "Fine-grained reactive primitives built on closures, dependency Sets and automatic read-time tracking."},
                {"name": "Set (subscribers / deps)", "signature": "const subs = new Set(); subs.add(effect);", "summary": "Deduplicates effect subscriptions and supports O(1) add/delete during tracking and cleanup."},
                {"name": "Array.prototype.at & spread snapshots", "signature": "effectStack.at(-1); [...subs]", "summary": "Safely restores nested active effects and iterates subscriber snapshots while effects unsubscribe."},
                {"name": "Object.is", "signature": "Object.is(next, value)", "summary": "Equality check used to skip no-op writes and unchanged memo propagation."},
                {"name": "queueMicrotask", "signature": "queueMicrotask(flush)", "summary": "Optionally defers scheduler flushes to coalesce multiple synchronous writes."},
                {"name": "WeakMap (optional)", "signature": "const seen = new WeakMap();", "summary": "Tracks visited object pairs in cycle-safe JSON diffing without leaking memory."},
                {"name": "useSyncExternalStore (React)", "signature": "useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot)", "summary": "React hook that subscribes to external stores such as signals without tearing."},
                {"name": "Proxy / Reflect (Module 9)", "signature": "new Proxy(obj, { get, set })", "summary": "Auto-wraps nested objects so property reads/writes participate in signal tracking."}
            ],
            "starter": r"""let activeEffect = null;
const effectStack = [];
let batchDepth = 0;
let flushing = false;
const pending = new Set();

function cleanup(effect) {
  for (const subs of effect.deps) subs.delete(effect);
  effect.deps.clear();
}

function flush() {
  if (flushing) return;
  flushing = true;
  try {
    while (pending.size) {
      const eff = pending.values().next().value;
      pending.delete(eff);
      eff.run();
    }
  } finally {
    flushing = false;
  }
}

function batch(fn) {
  batchDepth++;
  try {
    return fn();
  } finally {
    batchDepth--;
    if (batchDepth === 0) flush();
  }
}

function schedule(effect) {
  pending.add(effect);
  if (batchDepth === 0 && !flushing) flush();
}

function createSignal(initial) {
  let value = initial;
  const subs = new Set();
  const read = () => {
    if (activeEffect) {
      subs.add(activeEffect);
      activeEffect.deps.add(subs);
    }
    return value;
  };
  const write = (next) => {
    if (Object.is(next, value)) return;
    value = next;
    batch(() => {
      for (const eff of [...subs]) schedule(eff);
    });
  };
  return [read, write];
}

function createEffect(fn) {
  const effect = {
    deps: new Set(),
    run() {
      cleanup(effect);
      effectStack.push(effect);
      activeEffect = effect;
      try { fn(); } finally {
        effectStack.pop();
        activeEffect = effectStack.at(-1) ?? null;
      }
    },
  };
  effect.run();
  return () => cleanup(effect);
}

function createMemo(fn) {
  let value;
  let initialized = false;
  const [read, write] = createSignal(undefined);
  createEffect(() => {
    const next = fn();
    if (!initialized || !Object.is(next, value)) {
      initialized = true;
      value = next;
      write(next);
    }
  });
  return read;
}

const [hp, setHp] = createSignal(80);
const doubled = createMemo(() => hp() * 2);
createEffect(() => console.log("HUD HP ->", hp(), "| doubled ->", doubled()));

setHp(100);
setHp(100);
batch(() => { setHp(45); setHp(60); });

const [useA, setUseA] = createSignal(true);
const [a, setA] = createSignal("A1");
const [b, setB] = createSignal("B1");
const stop = createEffect(() => console.log("branch:", useA() ? a() : b()));
setA("A2");
setUseA(false);
setA("A3");
setB("B2");
stop();

const [n, setN] = createSignal(1);
const twice = createMemo(() => n() * 2);
const plusOne = createMemo(() => n() + 1);
const seen = [];
createEffect(() => seen.push(`${twice()},${plusOne()}`));
setN(2);
console.log("glitch-free diamond:", seen.join(" | "));
""",
            "quiz": [
                {
                    "id": "js-m10-q1", "kind": "predict",
                    "question": "How many times does `console.log` fire after `createEffect(() => console.log(hp()))` with signal initial value 80, followed by `setHp(100); setHp(100); setHp(45);`?",
                    "options": ["1", "2", "3 (initial run + setHp(100) + setHp(45); duplicate 100 skipped by Object.is)", "4"],
                    "answer": 2,
                    "explanation": "The effect runs once immediately to register dependencies, re-runs on `setHp(100)`, skips the duplicate `setHp(100)` because of `Object.is`, then runs on `setHp(45)`."
                },
                {
                    "id": "js-m10-q2", "kind": "concept",
                    "question": "Why does `createEffect` restore `activeEffect` in a `try/finally`?",
                    "options": ["So even if `fn()` throws, `activeEffect` never leaks and unrelated future signal reads aren't subscribed to a dead effect", "To catch syntax errors", "To make the effect async", "Because `Set` requires `finally`"],
                    "answer": 0,
                    "explanation": "Global tracking state must always unwind. Restoring the previous effect from `effectStack` also makes nested effects work correctly."
                },
                {
                    "id": "js-m10-q3", "kind": "bug",
                    "question": "An effect runs `console.log(flag() ? a() : b())` but after `setFlag(false)`, changing `a` still re-runs the effect. Which missing piece fixes this?",
                    "options": ["`batch()` around `setFlag`", "Calling `cleanup(effect)` to remove the effect from all previously read signals' subscriber Sets before re-running", "Removing `Object.is`", "Making `a` and `b` plain variables"],
                    "answer": 1,
                    "explanation": "Dynamic dependencies require unsubscribing from old signals before each re-run; storing dependency Sets in `effect.deps` enables cleanup."
                },
                {
                    "id": "js-m10-q4", "kind": "predict",
                    "question": "What does this print?",
                    "code": "const [c, setC] = createSignal(2);\nconst d = createMemo(() => c() * 2);\nconst s = [];\ncreateEffect(() => s.push(`${c()}:${d()}`));\nsetC(3);\nsetC(3);\nconsole.log(s.join(\", \"));",
                    "options": ["2:4, 3:6", "2:4, 3:6, 3:6", "2:4, 3:4, 3:6", "3:6"],
                    "answer": 0,
                    "explanation": "Initial effect logs `2:4`. `setC(3)` updates the signal and memo in one batch so the effect runs once with `3:6`; the second `setC(3)` is a no-op under `Object.is`."
                },
                {
                    "id": "js-m10-q5", "kind": "concept",
                    "question": "Why do Signals NOT need a manual dependency array like React's `useEffect(fn, [count])`?",
                    "options": ["They poll on a timer", "Calling the getter `count()` while an effect is active automatically registers the subscription and records it for cleanup, so dependencies are always exact", "They watch every variable in the JS heap", "They rely on `eval` of the function source"],
                    "answer": 1,
                    "explanation": "Dynamic read-time tracking via the global `activeEffect` pointer captures exactly which signals each effect reads, eliminating stale dependency arrays."
                }
            ]
        },
    ]
