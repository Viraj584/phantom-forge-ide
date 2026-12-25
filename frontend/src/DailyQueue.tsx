import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Brain,
  CheckCircle2,
  XCircle,
  Play,
  Eye,
  EyeOff,
  ArrowRightLeft,
  Clock,
  Sparkles,
} from "lucide-react";
import { api, refresh } from "./api";
import { Editor } from "./Editor";
import type {
  GoldenRule,
  Kata,
  KataGradeResult,
  Language,
  Lesson,
  Progress,
} from "../../shared/api-types";

interface PortProblem {
  id: string;
  title: string;
  topic: string;
  python_ref: string;
  prompt: string;
  tests: { stdin: string; stdout: string }[];
  starters: Record<"rust" | "cpp" | "c", string>;
}

const PORT_PROBLEMS: PortProblem[] = [
  {
    id: "port-freq",
    title: "Frequency Map + Alphabetical Output",
    topic: "Dict / HashMap / std::map / qsort",
    prompt:
      "Port this Python word-frequency counter into idiomatic target code. Read whitespace-separated words from stdin and print `word:count` sorted alphabetically.",
    python_ref: `from collections import Counter
import sys

counts = Counter(sys.stdin.read().split())
for word in sorted(counts):
    print(f"{word}:{counts[word]}")`,
    tests: [
      { stdin: "rust c py rust c\n", stdout: "c:2\npy:1\nrust:2\n" },
      { stdin: "alpha beta alpha\n", stdout: "alpha:2\nbeta:1\n" },
    ],
    starters: {
      rust: `use std::collections::BTreeMap;\nuse std::io::{self, Read};\n\nfn main() {\n    let mut s = String::new();\n    io::stdin().read_to_string(&mut s).unwrap();\n    // Use BTreeMap::entry(w).or_insert(0)\n}\n`,
      cpp: `#include <iostream>\n#include <map>\n#include <string>\n\nint main() {\n    // std::map keeps keys sorted alphabetically\n}\n`,
      c: `#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n\nint main(void) {\n    // Read words, sort with qsort, group identical adjacent words\n    return 0;\n}\n`,
    },
  },
  {
    id: "port-filter-square",
    title: "Filter Evens, Square & Sum",
    topic: "Comprehensions -> Iterators / Ranges / Loop",
    prompt:
      "Port this Python generator sum to the target language using an idiomatic zero-allocation iterator/range/loop pipeline.",
    python_ref: `import sys

nums = [int(x) for x in sys.stdin.read().split()]
print(sum(x * x for x in nums if x % 2 == 0))`,
    tests: [
      { stdin: "1 2 3 4 5 6\n", stdout: "56\n" },
      { stdin: "-2 3 4\n", stdout: "20\n" },
    ],
    starters: {
      rust: `use std::io::{self, Read};\n\nfn main() {\n    let mut s = String::new();\n    io::stdin().read_to_string(&mut s).unwrap();\n    // .split_whitespace().filter_map(...).filter(...).map(...).sum::<i64>()\n}\n`,
      cpp: `#include <iostream>\n#include <ranges>\n#include <vector>\n\nint main() {\n    std::vector<long long> v;\n    long long x;\n    while (std::cin >> x) v.push_back(x);\n    // Use std::views::filter | std::views::transform\n}\n`,
      c: `#include <stdio.h>\n\nint main(void) {\n    long long x, sum = 0;\n    while (scanf("%lld", &x) == 1) {\n        // accumulate even squares\n    }\n    printf("%lld\\n", sum);\n    return 0;\n}\n`,
    },
  },
  {
    id: "port-dedup-order",
    title: "Order-Preserving Deduplication",
    topic: "dict.fromkeys -> HashSet / unordered_set",
    prompt:
      "Port Python's `dict.fromkeys` deduplication: keep only the first appearance of each integer in original order, printed space-separated.",
    python_ref: `import sys

nums = sys.stdin.read().split()
print(" ".join(dict.fromkeys(nums)))`,
    tests: [
      { stdin: "5 2 5 9 2 1\n", stdout: "5 2 9 1\n" },
      { stdin: "7 7 7\n", stdout: "7\n" },
    ],
    starters: {
      rust: `use std::collections::HashSet;\nuse std::io::{self, Read};\n\nfn main() {\n    let mut s = String::new();\n    io::stdin().read_to_string(&mut s).unwrap();\n    let mut seen = HashSet::new();\n    // Collect tokens where seen.insert(tok) returns true\n}\n`,
      cpp: `#include <iostream>\n#include <unordered_set>\n#include <vector>\n\nint main() {\n    std::unordered_set<int> seen;\n    std::vector<int> out;\n    int x;\n    while (std::cin >> x) {\n        if (seen.insert(x).second) out.push_back(x);\n    }\n    // Print out space-separated\n}\n`,
      c: `#include <stdio.h>\n\nint main(void) {\n    int out[256], n = 0, x;\n    while (scanf("%d", &x) == 1) {\n        // Check if x already in out[0..n), append if new\n    }\n    for (int i = 0; i < n; i++) printf("%d%c", out[i], i + 1 == n ? '\\n' : ' ');\n    return 0;\n}\n`,
    },
  },
  {
    id: "port-rle",
    title: "Run-Length Encode String",
    topic: "itertools.groupby -> Slices / Pointers",
    prompt:
      "Port this Python run-length encoder (`aaabbc` -> `a3b2c1`) into safe, bounds-checked target code.",
    python_ref: `from itertools import groupby

s = input().strip()
print("".join(f"{ch}{len(list(g))}" for ch, g in groupby(s)))`,
    tests: [
      { stdin: "aaabbc\n", stdout: "a3b2c1\n" },
      { stdin: "zzzz\n", stdout: "z4\n" },
    ],
    starters: {
      rust: `use std::io;\n\nfn main() {\n    let mut s = String::new();\n    io::stdin().read_line(&mut s).unwrap();\n    let bytes = s.trim().as_bytes();\n    // Group consecutive equal bytes and print char + count\n}\n`,
      cpp: `#include <iostream>\n#include <string>\n\nint main() {\n    std::string s;\n    if (!(std::cin >> s)) return 0;\n    // Walk runs of identical characters\n}\n`,
      c: `#include <stdio.h>\n\nint main(void) {\n    char s[256];\n    if (scanf("%255s", s) != 1) return 0;\n    // Walk runs with index i until s[i] == '\\0'\n    return 0;\n}\n`,
    },
  },
];

export function DailyQueue({
  language,
  strict,
  progress,
  lessons,
  onOpenBookPage,
  onJumpLesson,
}: {
  language: Language;
  strict: boolean;
  progress?: Progress;
  lessons?: Lesson[];
  onOpenBookPage?: (book: string, page: number) => void;
  onJumpLesson?: (lesson: Lesson) => void;
}) {
  const [subTab, setSubTab] = useState<"katas" | "port" | "rules" | "telemetry">("katas");
  const [selectedId, setSelectedId] = useState<string>("");
  const [ruleFilter, setRuleFilter] = useState("");
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [showHint, setShowHint] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [lastGrade, setLastGrade] = useState<KataGradeResult | null>(null);

  // Port-This state
  const [portTarget, setPortTarget] = useState<"rust" | "cpp" | "c">(
    language === "rust" || language === "cpp" || language === "c" ? language : "rust",
  );
  const [portIdx, setPortIdx] = useState(0);
  const [portDrafts, setPortDrafts] = useState<Record<string, string>>({});
  const [portRes, setPortRes] = useState<{
    passed: boolean;
    detail: string;
    stderr?: string;
  } | null>(null);

  const katasQuery = useQuery({
    queryKey: ["katas-due", language],
    queryFn: ({ signal }) =>
      api("GET /api/katas/due", { language, limit: 20 }, signal),
  });

  const rulesQuery = useQuery({
    queryKey: ["golden-rules", language],
    queryFn: ({ signal }) =>
      api("GET /api/library/rules", { language }, signal),
  });

  const rules: GoldenRule[] = (rulesQuery.data?.items ?? []).filter((r) => {
    const q = ruleFilter.trim().toLowerCase();
    return !q || `${r.rule} ${r.takeaway} ${r.book}`.toLowerCase().includes(q);
  });

  const items: Kata[] = katasQuery.data?.items ?? [];
  const activeKata = items.find((k) => k.id === selectedId) ?? items[0];
  const kataCode = activeKata
    ? (drafts[activeKata.id] ?? activeKata.starter)
    : "";
  const kataScrollRef = useRef<HTMLDivElement>(null);
  const portScrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setElapsed(0);
    setShowHint(false);
    setLastGrade(null);
    if (kataScrollRef.current) kataScrollRef.current.scrollTop = 0;
  }, [activeKata?.id]);

  useEffect(() => {
    if (portScrollRef.current) portScrollRef.current.scrollTop = 0;
  }, [portIdx, portTarget]);

  useEffect(() => {
    if (subTab !== "katas" || !activeKata) return;
    const t = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [subTab, activeKata?.id]);

  const gradeMut = useMutation({
    mutationFn: () =>
      api("POST /api/katas/grade", {
        kata_id: activeKata!.id,
        language: activeKata!.language,
        source: kataCode,
      }),
    onSuccess: (res) => {
      setLastGrade(res);
      katasQuery.refetch();
      refresh();
    },
  });

  const rateMut = useMutation({
    mutationFn: (rating: 1 | 2 | 3 | 4) =>
      api("POST /api/katas/rate", { kata_id: activeKata!.id, rating }),
    onSuccess: (res) => {
      setLastGrade((prev) => (prev ? { ...prev, fsrs: res.fsrs } : prev));
      katasQuery.refetch();
      refresh();
    },
  });

  const portProb = PORT_PROBLEMS[portIdx];
  const portKey = `${portProb.id}:${portTarget}`;
  const portCode = portDrafts[portKey] ?? portProb.starters[portTarget];

  const portRunMut = useMutation({
    mutationFn: async () => {
      let passed = 0;
      let lastErr = "";
      for (const tc of portProb.tests) {
        const res = await api("POST /api/run", {
          language: portTarget,
          source: portCode,
          stdin: tc.stdin,
          strict,
        });
        if (res.stage !== "execute" || res.exit_code !== 0) {
          return {
            passed: false,
            detail: `Build/runtime failed on test ${passed + 1}/${portProb.tests.length}`,
            stderr: res.stderr,
          };
        }
        if (res.stdout.replace(/\r\n/g, "\n") === tc.stdout.replace(/\r\n/g, "\n")) {
          passed++;
          if (res.stderr.trim()) lastErr = res.stderr;
        } else {
          return {
            passed: false,
            detail: `Test ${passed + 1} mismatch: expected ${JSON.stringify(tc.stdout)}, got ${JSON.stringify(res.stdout)}`,
            stderr: res.stderr,
          };
        }
      }
      return {
        passed: true,
        detail: `Port verified (${passed}/${portProb.tests.length} tests passed in ${portTarget.toUpperCase()}${strict ? " · Strict" : ""})!`,
        stderr: lastErr,
      };
    },
    onSuccess: (r) => setPortRes(r),
  });

  return (
    <section className="grow column daily-root">
      <div className="sub-bar daily-subbar">
        <button
          className="ghost micro tab-word"
          aria-pressed={subTab === "katas"}
          onClick={() => setSubTab("katas")}
        >
          FSRS KATAS
          {(katasQuery.data?.due_count ?? 0) > 0 && (
            <span className="count-tag">{katasQuery.data?.due_count}</span>
          )}
        </button>
        <button
          className="ghost micro tab-word"
          aria-pressed={subTab === "port"}
          onClick={() => setSubTab("port")}
        >
          PORT THIS
        </button>
        <button
          className="ghost micro tab-word"
          aria-pressed={subTab === "rules"}
          onClick={() => setSubTab("rules")}
        >
          BOOK RULES ({rulesQuery.data?.items.length ?? 0})
        </button>
        <button
          className="ghost micro tab-word"
          aria-pressed={subTab === "telemetry"}
          onClick={() => setSubTab("telemetry")}
        >
          TELEMETRY
        </button>
        <span className="fill" />
        <small className="muted-copy mono">
          {subTab === "katas"
            ? `${katasQuery.data?.due_count ?? 0} DUE · ${katasQuery.data?.total_count ?? 0} TOTAL (${language.toUpperCase()})`
            : subTab === "port"
              ? "PYTHON → RUST / C++20 / C17"
              : subTab === "rules"
                ? "DISTILLED FROM YOUR 13 UPLOADED PDFS"
                : "MASTERY VELOCITY & ERROR TELEMETRY"}
        </small>
      </div>

      {subTab === "katas" ? (
        <div className="split grow">
          <aside className="sidebar scroll">
            <div className="sidebar-head">
              <span className="sidebar-lang">RECALL QUEUE</span>
              <span className="mono">{items.length}</span>
            </div>
            {!items.length && (
              <p className="muted-copy pad-sm">
                No katas for {language}. Switch language to Python, Rust, C, or C++.
              </p>
            )}
            {items.map((k) => (
              <button
                key={k.id}
                className={"nav-item " + (k.id === activeKata?.id ? "active" : "")}
                onClick={() => setSelectedId(k.id)}
              >
                <span className="nav-num">P{k.phase}</span>
                <span className="nav-title">{k.title}</span>
                <span
                  className={
                    "fsrs-pill " +
                    (k.fsrs.status === "due"
                      ? "due"
                      : k.fsrs.status === "scheduled"
                        ? "ok"
                        : "new")
                  }
                >
                  {k.fsrs.status === "scheduled"
                    ? `${k.fsrs.interval_days}d`
                    : k.fsrs.status.toUpperCase()}
                </span>
              </button>
            ))}
          </aside>

          {activeKata ? (
            <div className="split grow">
              <div ref={kataScrollRef} className="lecture-pane scroll">
                <div className="lecture-inner">
                  <div className="lecture-kicker">
                    <span className="mono gold-text">
                      PHASE {activeKata.phase} · {activeKata.topic.toUpperCase()} · TARGET{" "}
                      {activeKata.target_seconds}S
                    </span>
                    <span className="fill" />
                    <span
                      className={
                        "mono " + (elapsed > activeKata.target_seconds ? "bad" : "gold-text")
                      }
                    >
                      <Clock /> {elapsed}s
                    </span>
                  </div>
                  <h1 className="lecture-h1">{activeKata.title}</h1>
                  <p className="lecture-lead">{activeKata.prompt_md}</p>

                  {activeKata.examples.map((ex, i) => (
                    <div key={i} className="ex-block">
                      <h3 className="section-eyebrow">Example {i + 1} · Input</h3>
                      <pre className="diagram-pre">{ex.stdin || "(empty)"}</pre>
                      <h3 className="section-eyebrow">Expected Output</h3>
                      <pre className="diagram-pre">{ex.stdout}</pre>
                    </div>
                  ))}

                  <div className="row gap-sm" style={{ marginTop: 14 }}>
                    <button
                      className="ghost micro"
                      onClick={() => setShowHint((v) => !v)}
                    >
                      {showHint ? <EyeOff /> : <Eye />}{" "}
                      {showHint ? "Hide Signature Hint" : "Peek Signature Hint"}
                    </button>
                    <button
                      className="ghost micro"
                      onClick={() =>
                        setDrafts((d) => ({ ...d, [activeKata.id]: activeKata.starter }))
                      }
                    >
                      Reset Blank
                    </button>
                  </div>
                  {showHint && (
                    <pre className="diagram-pre" style={{ marginTop: 8 }}>
                      {activeKata.signature_hint}
                    </pre>
                  )}

                  <div className="fsrs-meta">
                    <small className="mono muted-copy">
                      FSRS · reps: {activeKata.fsrs.reps} · lapses: {activeKata.fsrs.lapses} ·
                      stability: {activeKata.fsrs.stability}d · difficulty:{" "}
                      {activeKata.fsrs.difficulty}
                    </small>
                  </div>

                  {lastGrade && (
                    <div className="drill-feedback">
                      <div className={lastGrade.passed ? "ok row gap-sm" : "bad row gap-sm"}>
                        {lastGrade.passed ? <CheckCircle2 /> : <XCircle />}
                        <strong>{lastGrade.feedback}</strong>
                      </div>
                      {lastGrade.diagnostics.map((d, i) => (
                        <p key={i} className="bad mono">
                          {d.line ? `L${d.line}: ` : ""}
                          {d.message}
                        </p>
                      ))}
                      <div className="fsrs-rate-row">
                        <small className="muted-copy">Rate recall difficulty (FSRS-4.5):</small>
                        <div className="row gap-xs">
                          <button
                            className="ghost micro bad"
                            disabled={rateMut.isPending}
                            onClick={() => rateMut.mutate(1)}
                          >
                            1 Again (~1h)
                          </button>
                          <button
                            className="ghost micro gold-text"
                            disabled={rateMut.isPending}
                            onClick={() => rateMut.mutate(2)}
                          >
                            2 Hard
                          </button>
                          <button
                            className="ghost micro ok"
                            disabled={rateMut.isPending}
                            onClick={() => rateMut.mutate(3)}
                          >
                            3 Good
                          </button>
                          <button
                            className="ghost micro accent-text"
                            disabled={rateMut.isPending}
                            onClick={() => rateMut.mutate(4)}
                          >
                            4 Easy
                          </button>
                        </div>
                        <small className="mono ok">
                          Next review scheduled in {lastGrade.fsrs.interval_days} day(s)
                        </small>
                      </div>
                    </div>
                  )}
                </div>
              </div>

              <section className="column grow editor-shell">
                <div className="sub-bar">
                  <span className="sub-title fill">
                    Write From Memory · {activeKata.language.toUpperCase()}
                  </span>
                  <button
                    className="primary micro"
                    disabled={gradeMut.isPending}
                    onClick={() => gradeMut.mutate()}
                  >
                    <Play /> {gradeMut.isPending ? "Checking…" : "Verify Recall"}
                  </button>
                </div>
                <Editor
                  key={activeKata.id}
                  language={activeKata.language}
                  source={kataCode}
                  edit={(val) =>
                    setDrafts((d) => ({ ...d, [activeKata.id]: val }))
                  }
                  diagnostics={lastGrade?.diagnostics}
                />
              </section>
            </div>
          ) : null}
        </div>
      ) : subTab === "rules" ? (
        <div className="grow scroll pad-lg">
          <div className="rules-wrap">
            <div className="row gap-sm" style={{ marginBottom: 16 }}>
              <div className="fill">
                <div className="section-eyebrow">13-BOOK DISTILLATION · {language.toUpperCase()} + SYSTEMS</div>
                <h1 className="lecture-h1" style={{ margin: "4px 0" }}>
                  Golden Rules &amp; Idioms Deck
                </h1>
              </div>
              <input
                className="line-input"
                style={{ width: 280 }}
                placeholder="Filter items, traps, books…"
                value={ruleFilter}
                onChange={(e) => setRuleFilter(e.target.value)}
              />
            </div>
            <div className="book-refs-list">
              {rules.map((r) => (
                <div key={r.id} className="rule-row">
                  <div className="row gap-sm">
                    <strong className="fill rule-title">{r.rule}</strong>
                    <button
                      type="button"
                      className="ghost micro gold-text"
                      onClick={() => onOpenBookPage?.(r.book, r.page)}
                    >
                      {r.book} · p. {r.page} →
                    </button>
                  </div>
                  <p className="book-ref-excerpt">{r.takeaway}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : subTab === "telemetry" ? (
        <div className="grow scroll pad-lg">
          <div className="rules-wrap">
            <div className="section-eyebrow">PERFORMANCE TELEMETRY &amp; HEATMAP</div>
            <h1 className="lecture-h1" style={{ margin: "4px 0 20px" }}>
              Mastery Velocity &amp; Weak-Spot Radar
            </h1>

            <div className="tel-kpi-strip">
              <div className="tel-kpi">
                <span className="tel-val doto">
                  {progress?.completed.filter((c) => c.kind === "lesson").length ?? 0}
                  <small>/{lessons?.length ?? 100}</small>
                </span>
                <span className="tel-lbl">CHAPTERS MASTERED</span>
              </div>
              <div className="tel-kpi">
                <span className="tel-val doto">
                  {progress?.feynman_proofs?.filter((p) => p.passed).length ?? 0}
                </span>
                <span className="tel-lbl">FEYNMAN PROOFS</span>
              </div>
              <div className="tel-kpi">
                <span className="tel-val doto gold-text">
                  {progress?.weak_spots?.length ?? 0}
                </span>
                <span className="tel-lbl">ACTIVE WEAK SPOTS</span>
              </div>
              <div className="tel-kpi">
                <span className="tel-val doto">
                  {progress?.study_minutes_today ?? 0}m
                </span>
                <span className="tel-lbl">STUDIED TODAY</span>
              </div>
            </div>

            <h3 className="section-eyebrow" style={{ marginTop: 28 }}>
              4-LANGUAGE MASTERY SEGMENTS
            </h3>
            <div className="tel-lang-list">
              {(["python", "rust", "c", "cpp"] as const).map((lg) => {
                const track = (lessons ?? []).filter((l) => l.language === lg);
                const doneSet = new Set(
                  (progress?.completed ?? [])
                    .filter((c) => c.kind === "lesson")
                    .map((c) => c.id),
                );
                const doneCount = track.filter((l) => doneSet.has(l.id)).length;
                const remMins = track
                  .filter((l) => !doneSet.has(l.id))
                  .reduce((acc, l) => acc + (l.sprint_minutes ?? 30), 0);
                const pct = Math.round((doneCount / Math.max(1, track.length)) * 100);
                return (
                  <div key={lg} className="tel-lang-row">
                    <div className="row gap-sm">
                      <strong className="mono" style={{ width: 78 }}>
                        {lg === "cpp" ? "C++20" : lg.toUpperCase()}
                      </strong>
                      <div className="seg-bar fill">
                        {track.map((l) => (
                          <button
                            key={l.id}
                            type="button"
                            title={`Ch ${l.module ?? "?"}: ${l.title}`}
                            className={"seg-cell " + (doneSet.has(l.id) ? "done" : "")}
                            onClick={() => onJumpLesson?.(l)}
                          />
                        ))}
                      </div>
                      <span className="doto tel-pct">{pct}%</span>
                      <span className="mono muted-copy" style={{ width: 96, textAlign: "right" }}>
                        {doneCount}/{track.length} · ~{Math.ceil(remMins / 60)}h
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>

            <h3 className="section-eyebrow" style={{ marginTop: 28 }}>
              COMPILER &amp; RUNTIME ERROR PATTERNS (SQLITE TELEMETRY)
            </h3>
            {!(progress?.top_errors?.length) ? (
              <p className="muted-copy">
                Zero logged errors yet — run code with Strict Coach ON to automatically map your blind spots.
              </p>
            ) : (
              <div className="book-refs-list">
                {progress.top_errors.map((er, i) => (
                  <div key={`${er.language}-${er.category}-${i}`} className="rule-row">
                    <div className="row gap-sm">
                      <span className="mono accent-text">{er.language.toUpperCase()}</span>
                      <strong className="fill">{er.category.replace(/_/g, " ")}</strong>
                      <span className="doto gold-text">{er.seen_count}×</span>
                    </div>
                    <p className="book-ref-excerpt mono">{er.message}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="split grow">
          <aside className="sidebar scroll">
            <div className="sidebar-head">
              <span className="sidebar-lang">PORT FROM PYTHON</span>
              <span className="mono">{PORT_PROBLEMS.length}</span>
            </div>
            {PORT_PROBLEMS.map((p, idx) => (
              <button
                key={p.id}
                className={"nav-item " + (idx === portIdx ? "active" : "")}
                onClick={() => {
                  setPortIdx(idx);
                  setPortRes(null);
                }}
              >
                <span className="nav-num">0{idx + 1}</span>
                <span className="nav-title">{p.title}</span>
              </button>
            ))}
          </aside>
          <div className="split grow">
            <div ref={portScrollRef} className="lecture-pane scroll">
              <div className="lecture-inner">
                <div className="lecture-kicker">
                  <span className="mono gold-text">
                    ROSETTA PORT · {portProb.topic.toUpperCase()}
                  </span>
                </div>
                <h1 className="lecture-h1">{portProb.title}</h1>
                <p className="lecture-lead">{portProb.prompt}</p>
                <h3 className="section-eyebrow">Reference Python Solution</h3>
                <pre className="diagram-pre">{portProb.python_ref}</pre>
                {portProb.tests.map((t, i) => (
                  <div key={i} className="ex-block">
                    <h3 className="section-eyebrow">Test {i + 1}</h3>
                    <pre className="diagram-pre">
                      stdin: {t.stdin.trim()} → stdout: {t.stdout.trim()}
                    </pre>
                  </div>
                ))}
                {portRes && (
                  <div className="drill-feedback">
                    <div className={portRes.passed ? "ok row gap-sm" : "bad row gap-sm"}>
                      {portRes.passed ? <CheckCircle2 /> : <XCircle />}
                      <strong>{portRes.detail}</strong>
                    </div>
                    {portRes.stderr && (
                      <pre className="inline-stderr">{portRes.stderr}</pre>
                    )}
                  </div>
                )}
              </div>
            </div>
            <section className="column grow editor-shell">
              <div className="sub-bar">
                <span className="sub-title">Target Language:</span>
                {(["rust", "cpp", "c"] as const).map((t) => (
                  <button
                    key={t}
                    className="ghost micro"
                    aria-pressed={portTarget === t}
                    onClick={() => {
                      setPortTarget(t);
                      setPortRes(null);
                    }}
                  >
                    {t === "cpp" ? "C++20" : t.toUpperCase()}
                  </button>
                ))}
                <span className="fill" />
                <button
                  className="primary micro"
                  disabled={portRunMut.isPending}
                  onClick={() => portRunMut.mutate()}
                >
                  <Sparkles />{" "}
                  {portRunMut.isPending ? "Testing…" : "Verify Port"}
                </button>
              </div>
              <Editor
                key={portKey}
                language={portTarget}
                source={portCode}
                edit={(val) =>
                  setPortDrafts((d) => ({ ...d, [portKey]: val }))
                }
              />
            </section>
          </div>
        </div>
      )}
    </section>
  );
}
