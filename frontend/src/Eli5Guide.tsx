import { useEffect, useMemo, useRef, useState } from "react";
import { BookOpen, Search, Sparkles, X, ArrowRight } from "lucide-react";
import type { Language, Lesson } from "../../shared/api-types";

export interface Eli5TrackMeta {
  id: Language;
  label: string;
  tagline: string;
}

export const ELI5_FOUNDATIONS = {
  intro:
    "Pull up a tiny chair! Before memorizing any syntax, picture the two real pieces inside your laptop that EVERY language talks to:",
  hardware: [
    {
      name: "The CPU (The Robot Chef)",
      body: "A super-fast, super-literal robot that can do a billion tiny chores per second—but has zero common sense. If you forget to tell it to open the fridge before grabbing the milk, it smashes right through the door.",
    },
    {
      name: "RAM / Memory (The Giant Locker Hallway)",
      body: "Millions of tiny numbered cubbies (#0, #1, #2, #3…). Every number, letter, picture, and game character lives inside these cubbies.",
    },
    {
      name: "The Stack vs. The Heap",
      body: "The Stack is the small desk right in front of you—super fast, and swept clean the second you finish a chore. The Heap is the giant toy warehouse down the hall—fits huge things, stays around as long as you need, and somebody has to clean it up.",
    },
  ],
  tracks: [
    {
      id: "python" as Language,
      label: "Python",
      tagline:
        "Giving orders to a friendly, super-smart helper who cleans up the lockers for you so you can think big and build AI fast.",
    },
    {
      id: "c" as Language,
      label: "C17",
      tagline:
        "Walking straight into the locker hallway yourself with a flashlight—super fast, total control, zero training wheels.",
    },
    {
      id: "cpp" as Language,
      label: "C++20",
      tagline:
        "C upgraded with self-cleaning robot boxes and reusable LEGO blueprints (used for games, browsers, and rockets).",
    },
    {
      id: "rust" as Language,
      label: "Rust",
      tagline:
        "As fast as C and C++, except a strict safety teacher checks your plan before you press Play so you can never break a locker or fight over the same toy.",
    },
    {
      id: "javascript" as Language,
      label: "JavaScript",
      tagline:
        "The puppet strings inside web browsers that make pages react to clicks, timers, and messages without freezing.",
    },
    {
      id: "asm_x86_64" as Language,
      label: "x86-64 ASM",
      tagline:
        "Whispering raw robot instructions directly into the CPU's tiny pockets (registers) with zero middleman.",
    },
  ] satisfies Eli5TrackMeta[],
};

export const ELI5_BY_ID: Record<string, string> = {
  // ── PYTHON (20) ──
  "py-01-syntax-vars":
    "Teaching the robot to read top-to-bottom. Spaces on the left act like 'these steps belong inside this room.' Giving values name tags.",
  "py-02-syntax-operators":
    "Doing math in the right order (just like PEMDAS in school) and asking Yes/No (True/False) questions.",
  "py-03-syntax-control":
    "Teaching the robot 'if it's raining, grab an umbrella' (if), 'do this 10 times' (for/while), and sorting shapes into matching holes (match).",
  "py-04-syntax-functions-io":
    "Packing a recipe you use a lot into a single button (def) so you press one button instead of repeating 20 steps, and printing neat reports.",
  "py-05-data-model":
    "Python variables are sticky notes, NOT boxes! Putting two sticky notes on the same toy box means painting the toy changes what both notes point to.",
  "py-06-numbers-bytes":
    "Computers don't know letters or emojis—they only know numbers ('A' is 65, '🚀' is 4 secret bytes!). How human text turns into raw bytes and back.",
  "py-07-lists-tuples-slicing":
    "A list is a stretchy train you can add/remove cars from; a tuple is a super-glued train you can't change. Slicing cuts out middle cars; deep copy copies the toys inside too.",
  "py-08-dicts-sets":
    "A dict is a magic cubby wall where you shout a name ('Pikachu') and jump straight to its cubby in 1 step! A set is a bag that refuses duplicate stickers.",
  "py-09-comprehensions-strings":
    "One-line toy-making conveyor belts ([x*2 for x in nums]), lazy snack dispensers that only bake the next cookie when you ask, and scissors/glue for text.",
  "py-10-iteration-builtins":
    "Lining two trains side-by-side (zip), numbering every seat (enumerate), checking if every or any kid is ready (all/any), and sorting without losing track.",
  "py-11-closures-decorators":
    "A closure is a kid who remembers a secret snack tucked in their backpack even after leaving home. A decorator is gift-wrapping a button so it auto-logs or retries whenever pressed.",
  "py-12-oop-dunders":
    "Making your own toy blueprints (class) and teaching Python what + or | means for your custom toys—like snapping LEGO pipes together (step1 | step2).",
  "py-13-exceptions-files":
    "Putting safety mattresses under code that might trip (try/except) and saving toys into real files (JSON/CSV) so they survive when you turn off the computer.",
  "py-14-stdlib-mastery":
    "Using Python's built-in toolbox (clocks, queues, text splitters) to build a real log-reading machine without installing anything extra.",
  "py-15-typing-pydantic":
    "Putting picture labels on every box ('ONLY apples go here!') and using a strict bouncer (like Pydantic) to reject broken data before it crashes your app.",
  "py-16-generators-context":
    "Pausing a story mid-sentence and resuming later (yield—just like ChatGPT typing word-by-word!), and 'with' blocks that guarantee you always close the fridge door even if you trip.",
  "py-17-async-concurrency":
    "One chef cooking 5 dishes at once: while pasta boils, chop carrots instead of staring at the pot (async/await), plus hiring extra chefs for heavy lifting.",
  "py-18-descriptors-metaclasses":
    "Secret trapdoors that trigger whenever someone reads or writes obj.x, and the 'blueprint factory' that builds class blueprints themselves.",
  "py-19-genai-rag-math":
    "Turning sentences into map coordinates so you can find the closest matching page, counting token budgets so you don't overflow the AI's backpack, and retrying politely.",
  "py-20-langgraph-capstone":
    "Putting everything together into a mini AI helper that loops, uses tools, saves its progress at every step, and never gets stuck forever.",

  // ── C17 (20) ──
  "c-01-syntax-types":
    "Telling the compiler which tool manuals to read (#include), picking exact locker sizes (1-byte, 2-byte, 4-byte boxes), and measuring how many lockers a toy takes (sizeof).",
  "c-02-syntax-operators":
    "Tiny lockers automatically widen when doing math; never change the same locker twice in one breath or the robot gets confused!",
  "c-03-syntax-control":
    "Choosing paths (if/switch), repeating chores (for/while), and using one clean exit door (goto cleanup) so you never leave messy lockers behind.",
  "c-04-syntax-functions-io":
    "Handing a helper either a photocopy of your number OR your locker number so it can write an answer straight into your locker.",
  "c-05-pointers-memory":
    "A pointer is just a slip of paper with a locker number written on it! *p means 'walk to that locker and open it.' A double pointer (**p) points to the locker holding the other slip.",
  "c-06-arrays-arithmetic":
    "An array is a row of side-by-side lockers. Moving p + 1 doesn't add 1 inch—it hops straight to the next whole toy!",
  "c-07-strings-buffers":
    "C strings don't store their length—they just stick a tiny invisible STOP sign ('\\0') at the end. Forget the STOP sign and the robot keeps reading down the whole hallway!",
  "c-08-structs-alignment":
    "Packing different toys into one lunchbox (struct), why the CPU leaves tiny empty gaps to grab them fast (alignment), and a shape-shifting box with a label saying what's inside (tagged union).",
  "c-09-heap-ownership":
    "Renting big storage rooms from the warehouse (malloc), upgrading to a bigger room (realloc), and always returning the key (free) so you never run out of rooms.",
  "c-10-enums-typedefs-storage":
    "Giving complicated types short nicknames (typedef), naming choices (RED=0, GREEN=1), and sharing tools cleanly across multiple .c and .h files.",
  "c-11-bitwise-endianness":
    "Flipping individual tiny light switches (0/1) inside a single byte—and knowing whether the biggest digit sits in the left locker or the right locker!",
  "c-12-fn-pointers-vtables":
    "Even recipes live in lockers! You can hand someone the address of a recipe so they decide which rule to run (like giving a sorting robot a custom rule).",
  "c-13-preprocessor-linkage":
    "How your .c text goes through 4 factory stations (copy-paste macros → translate to assembly → machine bytes → stitch files together) to become a real runnable program.",
  "c-14-stdio-posix-io":
    "Why printf collects letters in a shopping cart before walking to the screen (buffering), versus handing raw bytes straight to the Linux operating system (read/write).",
  "c-15-processes-pipes-signals":
    "Cloning your whole kitchen into a child program (fork), connecting two kitchens with a one-way conveyor belt (pipe), and ringing emergency bells (signal).",
  "c-16-pthreads-atomics":
    "Two cooks sharing one kitchen: a mutex is the single bathroom key so only one cook enters at a time, and atomics are unbreakable 1-step moves.",
  "c-17-ub-sanitizers":
    "Breaking C's secret pinky-promises makes the robot do wild, unpredictable things—and using X-ray alarm goggles (ASan/UBSan) that scream the instant you step out of bounds.",
  "c-18-binary-protocols-mmap":
    "Reading packed network messages straight from raw bytes, circular conveyor belts that wrap around, and pretending a file on disk is a row of RAM lockers (mmap).",
  "c-19-custom-allocators":
    "Instead of calling the warehouse manager 1,000 times, rent one giant tray (arena), slice pieces off super fast, and clear the whole tray in one snap!",
  "c-20-systems-capstone":
    "Reading commands straight out of the original text without copying a single letter, storing tokens in your own arena, and running the right command instantly.",

  // ── C++20 (20) ──
  "cpp-01-syntax-init":
    "Using curly braces {} so C++ refuses to silently chop off decimals, and letting the compiler figure out obvious name-tag types (auto).",
  "cpp-02-syntax-control":
    "Keeping temporary toys locked inside the 'if' that needs them, walking cleanly through every toy (range-for), and the spaceship <=> that answers <, =, > all at once.",
  "cpp-03-syntax-functions":
    "Giving two helpers the same name for different toy types, and choosing between copying (T), peeking without touching (const T&), or editing (T&).",
  "cpp-04-syntax-classes":
    "Wrapping toys inside a protective shell where the door guards (methods) make sure the rules can never be broken (like keeping a bank balance valid).",
  "cpp-05-raii-smart-ptrs":
    "RAII is a hotel keycard that automatically turns off the lights and locks the door when you walk out—no forgotten free()! unique_ptr = one owner; shared_ptr = last person out cleans up.",
  "cpp-06-vector-array-memory":
    "std::array is a fixed egg carton. std::vector is a stretchy binder that buys a 2x bigger binder and moves your papers whenever full (so old page bookmarks go stale!).",
  "cpp-07-views-span-stringview":
    "Holding a transparent ruler over someone else's text or array to read a slice with zero copying—just never throw away the paper while still holding the ruler!",
  "cpp-08-associative-containers":
    "Choosing between a sorted phonebook (std::map) and an instant magic cubby table (unordered_map), and avoiding the trap where m['missing'] creates a blank entry!",
  "cpp-09-lambdas-closures":
    "Writing a tiny throwaway mini-helper right on the spot, choosing whether it packs a copy ([=]) or a live string ([&]) to outside variables.",
  "cpp-10-algorithms-ranges":
    "Using battle-tested sorting/searching LEGO bricks instead of hand-writing buggy for loops, and snapping lazy C++20 filter/transform pipes together.",
  "cpp-11-oop-vtables":
    "Letting a general 'Animal' sticker automatically call 'Dog::speak' or 'Cat::speak' via a hidden lookup chart (vtable)—and why stuffing a Dog into a tiny Animal box slices Dog parts off!",
  "cpp-12-move-forwarding":
    "Instead of unloading 1,000 boxes from Truck A into Truck B (copy), just hand over Truck A's keys (move)!",
  "cpp-13-templates-concepts":
    "Cookie-cutter blueprints that stamp out fast custom code for any type, concepts that say 'only number-like dough allowed!', and doing math before the game even starts (constexpr).",
  "cpp-14-optional-variant-errors":
    "A gift box that clearly says 'might be empty' (std::optional), and a labeled multi-compartment box holding either a number, text, or error (std::variant).",
  "cpp-15-concurrency-jthread":
    "Smart helper threads (std::jthread) that automatically finish neatly and listen politely when asked 'hey, please stop now.'",
  "cpp-16-perf-soa-simd":
    "The CPU grabs toys in 64-byte shelf-loads. Packing the toys you use together side-by-side lets the CPU crunch 4–8 numbers in a single heartbeat!",
  "cpp-17-variadic-metaprog":
    "Recipes that accept any number of ingredients (1, 3, or 100) and fold them all together at compile time.",
  "cpp-18-coroutines-modules":
    "Functions that can hit Pause, save their desk in a little bookmark box, let someone else run, and hit Resume later—plus cleaner wall boundaries between files.",
  "cpp-19-custom-allocators-pmr":
    "Giving std::vector or std::string your own private stack scratchpad so it runs at blinding speed without ever bothering the main heap warehouse.",
  "cpp-20-capstone-lru":
    "Building a blazing-fast memory cache combining a hash map (instant lookup) + a recency chain (instant 'kick out the dustiest toy') protected by a lock.",

  // ── RUST (20) ──
  "rs-01-syntax-bindings":
    "In Rust, every box is sealed shut by default—you must explicitly write 'mut' to unlock it for edits. Shadowing lets you reuse a name for a freshly transformed toy.",
  "rs-02-syntax-expressions":
    "Almost everything in Rust hands back an answer (even { ... } blocks!). And if a counter hits its ceiling (255 + 1), you choose: crash loudly, wrap around, or stick at max.",
  "rs-03-syntax-control":
    "'if' and 'loop' can return values directly, and 'match' forces you to handle EVERY possible case so nothing ever slips through the cracks.",
  "rs-04-syntax-functions-fmt":
    "Packing clean recipes into rooms (mod) where everything is private unless you mark it 'pub' (public doorway).",
  "rs-05-ownership-moves":
    "Rule #1 of Rust: every heap toy has EXACTLY ONE owner. Hand a String to a friend → they own it now, your hands are empty (Move)! When the owner leaves, Drop auto-cleans it. Tiny numbers just Copy.",
  "rs-06-borrowing-slices":
    "Don't want to give your toy away? Lend it! Either many friends can look (&T), OR one friend can draw on it (&mut T)—never both at the same time!",
  "rs-07-strings-utf8":
    "String = you own the stretchy text box; &str = you're borrowing a window into text. Rust refuses to chop a 4-byte emoji in half!",
  "rs-08-structs-methods":
    "Designing custom toy shapes (struct) and gluing behaviors (impl) directly onto them.",
  "rs-09-enums-patterns":
    "Rust enums aren't just numbers—each choice can carry its own backpack of data! There is no null—only Option::Some(toy) or Option::None, and the compiler makes you check!",
  "rs-10-lifetimes-core":
    "Proving to the safety teacher ('a) that a borrowed toy will NEVER be held after the owner throws the real toy in the trash.",
  "rs-11-traits-generics":
    "A trait is a merit badge ('knows how to Draw', 'knows how to Compare'). Write one recipe that works for ANY toy wearing that badge!",
  "rs-12-errors-result":
    "Instead of surprise explosions, fallible recipes hand back Ok(answer) or Err(why), and '?' passes errors cleanly upstairs in one tiny symbol.",
  "rs-13-collections-entries":
    "Vec, HashMap, BTreeMap, and the slick .entry(key).or_insert(0) trick that walks to the cubby once instead of twice.",
  "rs-14-iterators-closures":
    "Snapping zero-overhead conveyor belts (.iter().filter().map().sum()) that the compiler melts into machine code as fast as hand-tuned C loops.",
  "rs-15-smart-pointers":
    "Putting toys in the warehouse (Box), sharing with a head-count sticker (Rc for 1 thread, Arc across threads), and checking borrow rules at runtime when needed (RefCell).",
  "rs-16-concurrency-channels":
    "Passing messages down safe tubes (channels), and Rust's Mutex<T> locks the actual toy inside the vault—you literally cannot touch it without holding the key!",
  "rs-17-async-futures":
    "A Future is an unstarted recipe that only steps forward when poked (poll), rings a doorbell (Waker) when data arrives, and gets nailed to one locker (Pin) so internal arrows never break.",
  "rs-18-advanced-lifetimes-types":
    "Encoding rules right into the type system—like making it impossible to compile a door you forgot to unlock first (typestate)!",
  "rs-19-macros-metaprog":
    "Code that writes repetitive code for you during compilation (like println! and #[derive(Debug)]).",
  "rs-20-unsafe-ffi-vm":
    "When you must step past the safety teacher (unsafe) to talk to C or raw pointers, wrap it in a tiny audited safe box—and build your own mini virtual CPU!",

  // ── JAVASCRIPT (10) ──
  "js-01-refs-coercion":
    "Tiny numbers copy themselves, objects share pointers; always use === so JS doesn't guess wildly, and use ?? so valid 0 or '' isn't accidentally erased.",
  "js-02-closures-scope":
    "Functions remember the toy room they were born in—even after they leave—and you can pass functions around like regular LEGO bricks.",
  "js-03-prototypes-this":
    "If a toy doesn't know a trick, it asks its parent blueprint (prototype chain), and 'this' depends on WHO called the trick!",
  "js-04-collections-pipelines":
    "Using Map/Set instead of plain objects, unpacking boxes in one line (destructuring), and transforming lists without mutating the original.",
  "js-05-iterators-generators":
    "Teaching any object how to line up one item at a time (Symbol.iterator) and writing pausable function* streams.",
  "js-06-event-loop":
    "How one single browser chef juggles clicks, timers, and Promises without freezing the screen: Finish current chore → Urgent microtasks → Next timer!",
  "js-07-promises-async":
    "A Promise is a restaurant buzzer that rings when food is ready; async/await lets you wait neatly without nesting 10 callbacks.",
  "js-08-modules-runtime":
    "Splitting code cleanly across files (import/export), packing data as JSON, and touching raw bytes with Buffers in Node.",
  "js-09-proxy-errors":
    "Putting an invisible butler (Proxy) in front of an object to intercept reads/writes, and chaining errors so you never lose the original clue.",
  "js-10-capstone-signals":
    "Building a tiny reactive spreadsheet brain in 30 lines where changing cell A automatically updates cell B!",

  // ── x86-64 ASSEMBLY (10) ──
  "asm-01-syscalls":
    "Placing numbers straight into the CPU's tiny pockets (rax, rdi, rsi, rdx) and knocking directly on Linux's door (syscall) to print text.",
  "asm-02-mov-lea-memory":
    "'mov' opens the locker and grabs the toy inside; 'lea' just calculates the locker number on a slip of paper without opening it!",
  "asm-03-alu-flags":
    "The CPU's built-in pocket calculator and its tiny dashboard warning lights (Zero, Carry, Sign flags) that light up after every math step.",
  "asm-04-jumps-loops":
    "There are no 'if' or 'for' words in hardware—just checking the warning lights and jumping to a labeled line (or picking smoothly with cmov).",
  "asm-05-stack-sysv-abi":
    "Stacking plates on your desk (push/pop), bookmarking where to return after a helper call (call/ret), and Linux's strict rulebook for which pocket holds which argument.",
  "asm-06-syscalls-io":
    "Asking Linux directly to read raw keyboard/stdin bytes into your locker buffer and echoing them right back out.",
  "asm-07-memory-strings":
    "Walking through raw byte arrays one locker at a time, safely widening tiny 1-byte values (movzx), and editing text in place.",
  "asm-08-bithacks-hex":
    "Slicing 4-bit nibbles with bit shifts and using a tiny 16-character lookup table to turn raw binary into hex text.",
  "asm-09-simd-sse":
    "Using extra-wide XMM pockets to add 4 numbers in parallel in a single CPU tick—how games and AI fly!",
  "asm-10-capstone-itoa":
    "Building your own number-to-text converter on the raw hardware stack and assembling a standalone Linux executable with zero C library!",
};

export function Eli5ChapterStrip({
  lessonId,
  title,
  showBridges = true,
  onToggleBridges,
  onOpenGuide,
  onAskEli5,
}: {
  lessonId: string;
  title: string;
  showBridges?: boolean;
  onToggleBridges?: () => void;
  onOpenGuide: () => void;
  onAskEli5: (prompt: string) => void;
}) {
  const blurb = ELI5_BY_ID[lessonId];
  if (!blurb) return null;

  return (
    <div className="eli5-strip">
      <div className="row gap-sm wrap">
        <span className="mono gold-text eli5-kicker">ELI5 · EXPLAIN LIKE I&apos;M 5</span>
        <span className="fill" />
        {onToggleBridges && (
          <button
            type="button"
            className="ghost micro"
            aria-pressed={showBridges}
            onClick={onToggleBridges}
            title="Show or hide inline ELI5 -> Deep Bridge explanations woven inside complex sections"
          >
            Inline Bridges: {showBridges ? "ON" : "OFF"}
          </button>
        )}
        <button type="button" className="ghost micro" onClick={onOpenGuide}>
          <BookOpen /> Full 100-Ch Map
        </button>
        <button
          type="button"
          className="ghost micro gold-text"
          onClick={() =>
            onAskEli5(
              `Explain "${title}" using the ELI5 -> Deep Bridge: start with a 5-year-old analogy (LEGOs, lockers, recipes), give a 1-to-1 bridge mapping every piece to the real CS/hardware terms, and keep 100% of the deep engineering mechanics intact.`,
            )
          }
        >
          <Sparkles /> Ask AI to ELI5
        </button>
      </div>
      <p className="eli5-copy">{blurb}</p>
    </div>
  );
}

export function Eli5GuideModal({
  lessons,
  currentLanguage,
  onJumpLesson,
  close,
}: {
  lessons: Lesson[];
  currentLanguage: Language;
  onJumpLesson: (lesson: Lesson) => void;
  close: () => void;
}) {
  const [filter, setFilter] = useState<Language | "all">("all");
  const [q, setQ] = useState("");
  const bodyRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (bodyRef.current) bodyRef.current.scrollTop = 0;
  }, [filter]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") close();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [close]);

  const byLang = useMemo(() => {
    const query = q.trim().toLowerCase();
    const order: Language[] = ["python", "c", "cpp", "rust", "javascript", "asm_x86_64"];
    return order
      .filter((lang) => filter === "all" || filter === lang)
      .map((lang) => {
        const meta = ELI5_FOUNDATIONS.tracks.find((t) => t.id === lang)!;
        const items = lessons
          .filter((l) => l.language === lang)
          .sort((a, b) => (a.module ?? 0) - (b.module ?? 0))
          .filter((l) => {
            if (!query) return true;
            const eli5 = ELI5_BY_ID[l.id] ?? "";
            return `${l.title} ${l.phase_title ?? ""} ${eli5} ${meta.label}`
              .toLowerCase()
              .includes(query);
          });
        return { meta, items };
      })
      .filter((g) => g.items.length > 0);
  }, [lessons, filter, q]);

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="ELI5 Complete Computer Science Curriculum"
      onClick={close}
    >
      <div className="modal-sheet eli5-modal" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-head">
          <Sparkles className="gold-icon" />
          <span className="drawer-title fill">
            ELI5 · Complete 100-Chapter Computer Science Teacher&apos;s Map
          </span>
          <button
            type="button"
            className="ghost micro"
            onClick={() => setFilter(filter === currentLanguage ? "all" : currentLanguage)}
          >
            {filter === currentLanguage ? "Show All 100" : `Focus ${currentLanguage.toUpperCase()}`}
          </button>
          <button type="button" className="ghost icon-only" onClick={close} title="Close (Esc)">
            <X />
          </button>
        </div>

        <div className="eli5-controls">
          <div className="row gap-xs wrap">
            <button
              type="button"
              className="ghost micro tab-word"
              aria-pressed={filter === "all"}
              onClick={() => setFilter("all")}
            >
              ALL (100)
            </button>
            {ELI5_FOUNDATIONS.tracks.map((t) => (
              <button
                key={t.id}
                type="button"
                className="ghost micro tab-word"
                aria-pressed={filter === t.id}
                onClick={() => setFilter(t.id)}
              >
                {t.label.toUpperCase()}
              </button>
            ))}
          </div>
          <div className="eli5-search">
            <Search />
            <input
              className="line-input fill"
              placeholder="Search any concept or analogy (e.g. pointer, sticky note, mutex, RAII, async)…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
        </div>

        <div ref={bodyRef} className="modal-body scroll eli5-body">
          {!q.trim() && (
            <section className="eli5-foundations">
              <h2 className="section-eyebrow">
                First: What Even Is a Computer? (The Robot &amp; The Locker Hallway)
              </h2>
              <p className="muted-copy" style={{ marginTop: 6 }}>
                {ELI5_FOUNDATIONS.intro}
              </p>
              <div className="eli5-hw-list">
                {ELI5_FOUNDATIONS.hardware.map((hw) => (
                  <div key={hw.name} className="eli5-hw-row">
                    <strong className="gold-text">{hw.name}</strong>
                    <p>{hw.body}</p>
                  </div>
                ))}
              </div>
              {filter === "all" && (
                <>
                  <h3 className="section-eyebrow" style={{ marginTop: 18 }}>
                    Why Are We Learning All 6 Languages?
                  </h3>
                  <div className="eli5-hw-list">
                    {ELI5_FOUNDATIONS.tracks.map((t) => (
                      <div key={t.id} className="eli5-hw-row">
                        <strong className="accent-text">{t.label}</strong>
                        <p>{t.tagline}</p>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </section>
          )}

          {byLang.length === 0 && (
            <p className="muted-copy">No chapters match &ldquo;{q}&rdquo;.</p>
          )}

          {byLang.map(({ meta, items }) => (
            <section key={meta.id} className="eli5-track">
              <div className="eli5-track-head">
                <h2 className="eli5-track-title">
                  {meta.label} <span className="mono muted-copy">· {items.length} chapters</span>
                </h2>
                <p className="muted-copy" style={{ margin: "4px 0 0" }}>
                  {meta.tagline}
                </p>
              </div>
              <div className="eli5-list">
                {items.map((l) => (
                  <button
                    key={l.id}
                    type="button"
                    className="eli5-row"
                    onClick={() => {
                      onJumpLesson(l);
                      close();
                    }}
                  >
                    <span className="doto eli5-num">
                      {String(l.module ?? 1).padStart(2, "0")}
                    </span>
                    <div className="fill">
                      <div className="row gap-sm wrap">
                        <strong className="eli5-row-title">{l.title}</strong>
                        {l.phase_title && (
                          <small className="mono muted-copy">{l.phase_title}</small>
                        )}
                      </div>
                      <p className="eli5-row-copy">
                        {ELI5_BY_ID[l.id] ?? l.summary}
                      </p>
                    </div>
                    <span className="eli5-jump mono">
                      OPEN <ArrowRight />
                    </span>
                  </button>
                ))}
              </div>
            </section>
          ))}
        </div>
      </div>
    </div>
  );
}
