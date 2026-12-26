import { useState, useEffect, useRef, isValidElement, type ReactNode } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Highlight, themes } from "prism-react-renderer";
import {
  Timer,
  RotateCcw,
  Flame,
  Zap,
  CheckCircle2,
  XCircle,
  Settings2,
  Send,
  Trash2,
  Sparkles,
  Copy,
  Check,
  Code2,
  Play,
  Wrench,
  Eye,
  GraduationCap,
  BookOpen,
  RefreshCw,
  X,
} from "lucide-react";
import { api, client, refresh } from "./api";
import type {
  AstNode,
  BuiltinRef,
  ChatTurn,
  CustomDrill,
  FeynmanProof,
  Language,
  PopQuizQuestion,
  Progress,
  QuizGradeResult,
  QuizQuestion,
  RunResult,
  SyntaxDrill,
} from "../../shared/api-types";
import type { Draft } from "./Editor";

function normalizePrismLang(raw?: string): string {
  const l = (raw ?? "").toLowerCase().trim();
  if (!l || l === "text" || l === "txt" || l === "ascii" || l === "diagram") return "plain";
  if (l === "py" || l === "python3") return "python";
  if (l === "js" || l === "node") return "javascript";
  if (l === "ts") return "typescript";
  if (l === "rs") return "rust";
  if (l === "c++" || l === "cc" || l === "cxx") return "cpp";
  if (l === "asm" || l === "x86" || l === "x86_64" || l === "nasm" || l === "gas" || l === "s") return "nasm";
  return l;
}

function toRunLanguage(raw?: string): Language | null {
  const l = (raw ?? "").toLowerCase().trim();
  if (l === "py" || l === "python" || l === "python3") return "python";
  if (l === "rs" || l === "rust") return "rust";
  if (l === "c") return "c";
  if (l === "cpp" || l === "c++" || l === "cc") return "cpp";
  if (l === "js" || l === "javascript" || l === "node") return "javascript";
  if (l === "asm" || l === "nasm" || l === "gas" || l === "x86" || l === "asm_x86_64") return "asm_x86_64";
  return null;
}

function CodeBlock({
  code,
  lang,
  onLoadCode,
  allowInlineRun = false,
  predictDefault = false,
  lessonId,
}: {
  code: string;
  lang: string;
  onLoadCode?: (src: string) => void;
  allowInlineRun?: boolean;
  predictDefault?: boolean;
  lessonId?: string;
}) {
  const [copied, setCopied] = useState(false);
  const [inlineOut, setInlineOut] = useState<RunResult | null>(null);
  const [predictOpen, setPredictOpen] = useState(false);
  const [guess, setGuess] = useState("");
  const [predictResult, setPredictResult] = useState<{
    matched: boolean;
    actual: string;
    expected: string;
  } | null>(null);
  const prismLang = normalizePrismLang(lang);
  const runLang = allowInlineRun ? toRunLanguage(lang) : null;
  const isDiagram = prismLang === "plain";

  useEffect(() => {
    setInlineOut(null);
    setPredictOpen(false);
    setGuess("");
    setPredictResult(null);
  }, [code, lessonId]);

  const inlineRun = useMutation({
    mutationFn: () =>
      api("POST /api/run", { language: runLang!, source: code, opt_level: "-O0" }),
    onSuccess: (res) => setInlineOut(res),
  });

  const checkPredict = useMutation({
    mutationFn: async () => {
      const res = await api("POST /api/run", {
        language: runLang!,
        source: code,
        opt_level: "-O0",
      });
      setInlineOut(res);
      const actual = (res.stdout || res.stderr).replace(/\r\n/g, "\n").trim();
      const expected = guess.replace(/\r\n/g, "\n").trim();
      const matched = actual === expected;
      if (!matched && runLang) {
        const hash = code.slice(0, 28).replace(/\W+/g, "_");
        await api("POST /api/weak-spots/log", {
          id: `predict:${lessonId ?? "snippet"}:${hash}`,
          lesson_id: lessonId ?? "snippet",
          language: runLang,
          topic: "Predict-Before-Run Output",
        }).catch(() => {});
        refresh();
      }
      return { matched, actual, expected };
    },
    onSuccess: (r) => setPredictResult(r),
  });

  function copy() {
    void navigator.clipboard?.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1400);
  }

  return (
    <div className={"code-block " + (isDiagram ? "is-diagram" : "")}>
      {!isDiagram && (
        <div className="code-actions">
          <span className="code-lang">{lang || prismLang}</span>
          <span className="fill" />
          {runLang && (
            <>
              <button
                type="button"
                className="ghost micro gold-text"
                aria-pressed={predictOpen}
                onClick={() => {
                  setPredictOpen((v) => !v);
                  setPredictResult(null);
                }}
                title="PRIMM Predict-Before-Run: type expected output before running"
              >
                <Eye /> Predict
              </button>
              <button
                type="button"
                className="ghost micro ok"
                disabled={inlineRun.isPending}
                onClick={() => {
                  if (predictDefault && !predictResult && !predictOpen) {
                    setPredictOpen(true);
                    return;
                  }
                  inlineRun.mutate();
                }}
                title={
                  predictDefault && !predictResult
                    ? "Predict Mode active: enter prediction first"
                    : "Run this snippet inline right inside the lecture"
                }
              >
                <Play /> {inlineRun.isPending ? "Running…" : "Run"}
              </button>
            </>
          )}
          <button type="button" className="ghost micro" onClick={copy}>
            {copied ? <Check /> : <Copy />} {copied ? "Copied" : "Copy"}
          </button>
          {onLoadCode && (
            <button
              type="button"
              className="ghost micro accent-text"
              title="Load snippet into the split editor"
              onClick={() => onLoadCode(code)}
            >
              <Code2 /> Editor
            </button>
          )}
        </div>
      )}
      {isDiagram ? (
        <pre className="diagram-pre"><code>{code}</code></pre>
      ) : (
        <Highlight theme={themes.vsDark} code={code} language={prismLang as never}>
          {({ style, tokens, getLineProps, getTokenProps }) => (
            <pre className="hl-pre" style={{ ...style, background: "transparent" }}>
              {tokens.map((line, i) => (
                <div key={i} {...getLineProps({ line })}>
                  {line.map((token, key) => (
                    <span key={key} {...getTokenProps({ token })} />
                  ))}
                </div>
              ))}
            </pre>
          )}
        </Highlight>
      )}
      {predictOpen && runLang && (
        <div className="predict-strip">
          <small className="gold-text mono">
            PRIMM · PREDICT EXACT OUTPUT BEFORE REVEALING
          </small>
          <textarea
            rows={2}
            className="predict-input"
            placeholder="Type exact stdout you expect (Enter to check, Shift+Enter for newline)…"
            value={guess}
            onChange={(e) => setGuess(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && guess.trim()) {
                e.preventDefault();
                checkPredict.mutate();
              }
            }}
          />
          <div className="row gap-sm">
            <button
              type="button"
              className="primary micro"
              disabled={!guess.trim() || checkPredict.isPending}
              onClick={() => checkPredict.mutate()}
            >
              {checkPredict.isPending ? "Running…" : "Check Prediction"}
            </button>
            <button
              type="button"
              className="ghost micro"
              onClick={() => setPredictOpen(false)}
            >
              Cancel
            </button>
            {predictResult && (
              <span className={predictResult.matched ? "ok mono" : "bad mono"}>
                {predictResult.matched
                  ? "✓ Exact match!"
                  : "✗ Mismatch — logged to Weak Spots"}
              </span>
            )}
          </div>
          {predictResult && !predictResult.matched && (
            <div className="predict-diff">
              <div>
                <small className="muted-copy">Your prediction</small>
                <pre className="inline-stderr">{predictResult.expected || "(empty)"}</pre>
              </div>
              <div>
                <small className="muted-copy">Actual output</small>
                <pre className="inline-stdout">{predictResult.actual || "(empty)"}</pre>
              </div>
            </div>
          )}
        </div>
      )}
      {(inlineOut || inlineRun.error) && (
        <div className="inline-run-out">
          <div className="row gap-sm">
            <small className={inlineOut?.exit_code === 0 ? "ok mono" : "bad mono"}>
              {inlineRun.error
                ? inlineRun.error.message
                : `exit ${inlineOut?.exit_code ?? "?"} · ${inlineOut?.duration_ms ?? 0}ms`}
            </small>
            <span className="fill" />
            <button
              type="button"
              className="ghost icon-only micro"
              onClick={() => {
                setInlineOut(null);
                inlineRun.reset();
              }}
            >
              <X />
            </button>
          </div>
          {inlineOut?.stdout && <pre className="inline-stdout">{inlineOut.stdout}</pre>}
          {inlineOut?.stderr && <pre className="inline-stderr">{inlineOut.stderr}</pre>}
        </div>
      )}
    </div>
  );
}

function extractNodeText(node: ReactNode): string {
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(extractNodeText).join("");
  if (isValidElement<{ children?: ReactNode }>(node)) {
    return extractNodeText(node.props.children);
  }
  return "";
}

export function Reader({
  text,
  onLoadCode,
  allowInlineRun = true,
  predictDefault = false,
  lessonId,
  showEli5Bridges = true,
  onAskSection,
}: {
  text: string;
  onLoadCode?: (code: string) => void;
  allowInlineRun?: boolean;
  predictDefault?: boolean;
  lessonId?: string;
  showEli5Bridges?: boolean;
  onAskSection?: (heading: string) => void;
}) {
  return (
    <article className="monograph">
      <Markdown
        remarkPlugins={[remarkGfm]}
        components={{
          pre({ children }) {
            return <>{children}</>;
          },
          blockquote({ children }) {
            const plain = extractNodeText(children).trim();
            const isBridge = /^ELI5\s*(?:→|->)/i.test(plain);
            if (isBridge && !showEli5Bridges) return null;
            return (
              <blockquote className={isBridge ? "eli5-bridge" : undefined}>
                {children}
              </blockquote>
            );
          },
          h3({ children }) {
            const heading = extractNodeText(children).trim();
            if (!onAskSection || !heading) return <h3>{children}</h3>;
            return (
              <div className="h3-row">
                <h3 className="fill">{children}</h3>
                <button
                  type="button"
                  className="ghost micro h3-eli5-btn"
                  title="Ask Local AI to bridge this section from ELI5 intuition to deep engineering mechanics"
                  onClick={() => onAskSection(heading)}
                >
                  <Sparkles /> ELI5→Deep
                </button>
              </div>
            );
          },
          code({ className, children }) {
            const raw = String(children).replace(/\n$/, "");
            const match = /language-([\w+-]+)/.exec(className || "");
            const isBlock = Boolean(match) || raw.includes("\n");
            if (!isBlock) {
              return <code className="inline-code">{children}</code>;
            }
            return (
              <CodeBlock
                code={raw}
                lang={match?.[1] ?? "text"}
                allowInlineRun={allowInlineRun}
                predictDefault={predictDefault}
                lessonId={lessonId}
                onLoadCode={match?.[1] && normalizePrismLang(match[1]) !== "plain" ? onLoadCode : undefined}
              />
            );
          },
          table({ children }) {
            return (
              <div className="table-wrap">
                <table className="editorial-table">{children}</table>
              </div>
            );
          },
        }}
      >
        {text}
      </Markdown>
    </article>
  );
}

export function SyntaxDrillSection({
  lessonId,
  language,
  drill,
  currentSource,
  onLoadBroken,
}: {
  lessonId: string;
  language: Language;
  drill?: SyntaxDrill;
  currentSource: string;
  onLoadBroken: (code: string) => void;
}) {
  const [verdict, setVerdict] = useState<{ ok: boolean; msg: string; got?: string } | null>(null);

  useEffect(() => {
    setVerdict(null);
  }, [lessonId]);

  const checkFix = useMutation({
    mutationFn: async () => {
      const res = await api("POST /api/run", {
        language,
        source: currentSource,
        opt_level: "-O0",
      });
      const got = res.stdout.replace(/\r\n/g, "\n").trim();
      const exp = (drill?.expected_stdout ?? "").replace(/\r\n/g, "\n").trim();
      const ok = res.stage === "execute" && res.exit_code === 0 && got === exp;
      return {
        ok,
        msg: ok
          ? "Syntax drill PASSED! Your fixed code compiles and matches expected output."
          : res.stage !== "execute" || res.exit_code !== 0
            ? `Build/Run error: ${(res.stderr || res.diagnostics[0]?.message || "check syntax").slice(0, 220)}`
            : `Output mismatch — expected "${exp}", got "${got || "(empty)"}"`,
        got,
      };
    },
    onSuccess: (v) => setVerdict(v),
  });

  if (!drill) return null;

  return (
    <section className="lecture-section">
      <div className="row gap-sm">
        <Wrench className="gold-icon" />
        <h2 className="section-eyebrow fill" style={{ margin: 0 }}>
          Syntax Muscle-Memory Drill · Fix &amp; Run
        </h2>
        {verdict && (
          <strong className={verdict.ok ? "ok mono" : "bad mono"}>
            {verdict.ok ? "PASSED ✓" : "TRY AGAIN"}
          </strong>
        )}
      </div>
      <p className="muted-copy" style={{ marginTop: 10 }}>{drill.prompt}</p>
      <CodeBlock code={drill.broken_code} lang={language} onLoadCode={onLoadBroken} />
      <div className="row gap-sm wrap">
        <small className="mono">
          Expected stdout: <code className="inline-code">{drill.expected_stdout.trim()}</code>
        </small>
        <span className="fill" />
        <button className="subtle micro" onClick={() => onLoadBroken(drill.broken_code)}>
          <Code2 /> Load Broken Code
        </button>
        <button
          className="primary micro"
          disabled={checkFix.isPending}
          onClick={() => checkFix.mutate()}
        >
          <Play /> {checkFix.isPending ? "Checking…" : "Check My Editor Fix"}
        </button>
      </div>
      {verdict && (
        <div className={"quiz-exp " + (verdict.ok ? "ok" : "bad")} style={{ marginTop: 10 }}>
          {verdict.ok ? <CheckCircle2 /> : <XCircle />}
          <span>{verdict.msg}</span>
        </div>
      )}
    </section>
  );
}

/** Wraps lecture content with Option 10 Highlight-to-Ask Local AI floating pill (AI-19). */
export function LectureCanvas({
  resetKey,
  children,
  onAskSelection,
}: {
  resetKey?: string;
  children: React.ReactNode;
  onAskSelection: (quote: string) => void;
}) {
  const ref = useRef<HTMLElement>(null);
  const [sel, setSel] = useState<{ text: string; top: number; left: number } | null>(null);
  const [readPct, setReadPct] = useState(0);

  useEffect(() => {
    if (ref.current) {
      ref.current.scrollTop = 0;
    }
    setReadPct(0);
    setSel(null);
    window.getSelection()?.removeAllRanges();
  }, [resetKey]);

  function checkSelection() {
    const s = window.getSelection();
    const container = ref.current;
    if (!s || s.isCollapsed || !container) {
      setSel(null);
      return;
    }
    const txt = s.toString().trim();
    if (txt.length < 3 || !container.contains(s.anchorNode)) {
      setSel(null);
      return;
    }
    const rect = s.getRangeAt(0).getBoundingClientRect();
    const host = container.getBoundingClientRect();
    const top = Math.max(8, rect.top - host.top + container.scrollTop - 42);
    const left = Math.min(Math.max(12, rect.left - host.left), Math.max(12, host.width - 210));
    setSel({ text: txt.slice(0, 600), top, left });
  }

  function handleScroll() {
    if (sel) setSel(null);
    const el = ref.current;
    if (!el) return;
    const max = Math.max(1, el.scrollHeight - el.clientHeight);
    setReadPct(Math.min(100, Math.round((el.scrollTop / max) * 100)));
  }

  return (
    <section
      ref={ref}
      className="lecture-pane scroll"
      onMouseUp={checkSelection}
      onKeyUp={checkSelection}
      onScroll={handleScroll}
    >
      <div className="read-progress-track" aria-hidden="true">
        <div className="read-progress-fill" style={{ width: `${readPct}%` }} />
      </div>
      {sel && (
        <div
          className="highlight-pill-group"
          style={{ top: sel.top, left: sel.left }}
        >
          <button
            type="button"
            className="highlight-pill"
            onMouseDown={(e) => {
              e.preventDefault();
              onAskSelection(
                `Explain this passage using the ELI5 -> Deep Bridge (first like I am 5 with a concrete analogy, then a 1-to-1 bridge map to the real CS/hardware terms, then full under-the-hood depth without skipping anything):\n\n${sel.text}`,
              );
              setSel(null);
              window.getSelection()?.removeAllRanges();
            }}
          >
            <Sparkles /> ELI5 → Deep
          </button>
          <button
            type="button"
            className="highlight-pill highlight-pill-alt"
            onMouseDown={(e) => {
              e.preventDefault();
              onAskSelection(sel.text);
              setSel(null);
              window.getSelection()?.removeAllRanges();
            }}
          >
            Ask AI
          </button>
        </div>
      )}
      <div className="lecture-measure">{children}</div>
    </section>
  );
}

export function FeynmanSection({
  lessonId,
  language,
  topic,
  lectureMd,
  existing,
}: {
  lessonId: string;
  language: Language;
  topic: string;
  lectureMd?: string;
  existing?: FeynmanProof;
}) {
  const [text, setText] = useState(existing?.explanation ?? "");
  const [result, setResult] = useState<FeynmanProof | null>(existing ?? null);

  useEffect(() => {
    setText(existing?.explanation ?? "");
    setResult(existing ?? null);
  }, [lessonId, existing?.created_at]);

  const gradeMut = useMutation({
    mutationFn: () =>
      api("POST /api/feynman/grade", {
        lesson_id: lessonId,
        language,
        topic,
        explanation: text,
        lecture_md: lectureMd,
      }),
    onSuccess: (res) => {
      setResult(res);
      refresh();
    },
  });

  return (
    <section className="lecture-section">
      <div className="row gap-sm" style={{ marginBottom: 6 }}>
        <h3 className="section-eyebrow fill" style={{ margin: 0 }}>
          60-Second Feynman Mastery Proof → Tracewise
        </h3>
        {result?.passed && (
          <span className="mono ok">VERIFIED · {result.score}/100</span>
        )}
      </div>
      <p className="muted-copy" style={{ marginTop: 0, marginBottom: 10 }}>
        Explain <strong>{topic}</strong> in 2–3 plain sentences (how it works under the hood and what trap it avoids). Verified proofs sync directly into Tracewise.
      </p>
      <textarea
        rows={3}
        className="predict-input"
        placeholder="Write your own plain-English explanation (min 20 chars)…"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <div className="row gap-sm" style={{ marginTop: 10 }}>
        <button
          type="button"
          className="subtle micro"
          disabled={text.trim().length < 20 || gradeMut.isPending}
          onClick={() => gradeMut.mutate()}
        >
          {gradeMut.isPending ? "Grading against 13 books…" : "Verify Feynman Proof"}
        </button>
        {gradeMut.error && <small className="bad">{gradeMut.error.message}</small>}
      </div>
      {result && (
        <div className="drill-feedback" style={{ marginTop: 10 }}>
          <div className={result.passed ? "ok mono" : "gold-text mono"}>
            SCORE {result.score}/100 · {result.passed ? "SAVED TO TRACEWISE PROOFS" : "DEEPEN EXPLANATION"}
          </div>
          <p style={{ margin: "6px 0 0", fontSize: 13 }}>{result.feedback}</p>
        </div>
      )}
    </section>
  );
}

export function BuiltinsTable({ builtins }: { builtins?: BuiltinRef[] }) {
  if (!builtins?.length) return null;
  return (
    <section className="lecture-section">
      <h2 className="section-eyebrow">
        Official Docs Reference · {builtins.length} Core Symbols
      </h2>
      <div className="table-wrap">
        <table className="editorial-table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Signature / Idiom</th>
              <th>What it actually does</th>
            </tr>
          </thead>
          <tbody>
            {builtins.map((b) => (
              <tr key={b.name}>
                <td><code className="inline-code">{b.name}</code></td>
                <td><code className="inline-code">{b.signature}</code></td>
                <td>{b.summary}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function CheckpointQuiz({
  lessonId,
  language,
  questions,
}: {
  lessonId: string;
  language: Language;
  questions?: QuizQuestion[];
}) {
  const [picks, setPicks] = useState<Record<string, number>>({});
  const [graded, setGraded] = useState<QuizGradeResult | null>(null);

  useEffect(() => {
    setPicks({});
    setGraded(null);
  }, [lessonId]);

  const submit = useMutation({
    mutationFn: async () => {
      const answers = (questions ?? []).map((q) => ({
        question_id: q.id,
        selected: picks[q.id] ?? -1,
      }));
      const res = await api("POST /api/quiz/grade", {
        lesson_id: lessonId,
        language,
        answers,
      });
      refresh();
      return res;
    },
    onSuccess: (res) => setGraded(res),
  });

  if (!questions?.length) return null;
  const allPicked = questions.every((q) => picks[q.id] !== undefined);

  return (
    <section className="lecture-section">
      <div className="row gap-sm">
        <h2 className="section-eyebrow fill">
          Checkpoint Test · {questions.length} Questions
        </h2>
        {graded && (
          <strong className={graded.passed ? "ok mono" : "bad mono"}>
            {graded.score}/{graded.total} {graded.passed ? "PASSED" : "RETRY"}
          </strong>
        )}
      </div>

      <div className="quiz-list">
        {questions.map((q, idx) => {
          const r = graded?.results.find((x) => x.question_id === q.id);
          return (
            <div className="quiz-item" key={q.id}>
              <div className="quiz-q">
                <span className="q-tag">{q.kind}</span>
                <strong>
                  {idx + 1}. {q.question}
                </strong>
              </div>
              {q.code && <CodeBlock code={q.code} lang={language} />}
              <div className="quiz-options">
                {q.options.map((opt, oi) => {
                  const chosen = picks[q.id] === oi;
                  const stateCls = r
                    ? oi === r.expected
                      ? "opt-right"
                      : chosen
                        ? "opt-wrong"
                        : ""
                    : chosen
                      ? "opt-picked"
                      : "";
                  return (
                    <button
                      type="button"
                      key={oi}
                      className={"quiz-opt " + stateCls}
                      onClick={() => {
                        setPicks((prev) => ({ ...prev, [q.id]: oi }));
                        if (graded) setGraded(null);
                      }}
                    >
                      <span className="opt-key">{String.fromCharCode(65 + oi)}</span>
                      <span>{opt}</span>
                    </button>
                  );
                })}
              </div>
              {r && (
                <div className={"quiz-exp " + (r.correct ? "ok" : "bad")}>
                  {r.correct ? <CheckCircle2 /> : <XCircle />}
                  <span>{r.explanation}</span>
                </div>
              )}
            </div>
          );
        })}
      </div>

      <div className="row gap-sm pad-top">
        <button
          className="primary"
          disabled={!allPicked || submit.isPending}
          onClick={() => submit.mutate()}
        >
          {submit.isPending ? "Grading…" : "Grade Checkpoint"}
        </button>
        {graded && (
          <button
            className="ghost"
            onClick={() => {
              setPicks({});
              setGraded(null);
            }}
          >
            Retake
          </button>
        )}
        {graded?.lesson_completed && (
          <small className="ok">Lesson automatically completed</small>
        )}
        {submit.error && <small className="bad">{submit.error.message}</small>}
      </div>
    </section>
  );
}

export function PopQuizModal({
  language,
  languageName,
  weakSpotCount = 0,
  close,
}: {
  language: Language;
  languageName: string;
  weakSpotCount?: number;
  close: () => void;
}) {
  const [questions, setQuestions] = useState<PopQuizQuestion[]>([]);
  const [picks, setPicks] = useState<Record<string, number>>({});
  const [graded, setGraded] = useState<QuizGradeResult | null>(null);
  const [deadline, setDeadline] = useState<number>(Date.now() + 5 * 60000);
  const now = useNow();

  const load = useMutation({
    mutationFn: () => api("GET /api/quiz/pop", { language, count: 5 }),
    onSuccess: (d) => {
      setQuestions(d.questions);
      setPicks({});
      setGraded(null);
      setDeadline(Date.now() + Math.max(1, d.questions.length) * 60000);
    },
  });

  useEffect(() => {
    load.mutate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [language]);

  const grade = useMutation({
    mutationFn: async () => {
      const answers = questions.map((q) => ({
        question_id: q.id,
        selected: picks[q.id] ?? 0,
      }));
      const res = await api("POST /api/quiz/grade", { language, answers });
      refresh();
      return res;
    },
    onSuccess: (res) => setGraded(res),
  });

  const left = Math.max(0, Math.ceil((deadline - now) / 1000));
  const allPicked =
    questions.length > 0 && questions.every((q) => picks[q.id] !== undefined);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" onClick={close}>
      <div className="modal-sheet" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-head">
          <Zap />
          <span className="drawer-title fill">
            Rapid Pop-Quiz · {languageName} ({questions.length} Questions)
            {weakSpotCount > 0 ? ` · ${weakSpotCount} Weak Spots Prioritized` : ""}
          </span>
          <span className={"timer-readout " + (left <= 45 ? "urgent" : "")}>
            <Timer /> {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}
          </span>
          <button className="ghost icon-only" onClick={close}>
            <X />
          </button>
        </div>
        <div className="modal-body scroll">
          {load.isPending && <p className="muted-copy">Generating timed test…</p>}
          {load.error && <p className="bad">{load.error.message}</p>}
          <div className="quiz-list">
            {questions.map((q, idx) => {
              const r = graded?.results.find((x) => x.question_id === q.id);
              return (
                <div className="quiz-item" key={q.id}>
                  <div className="quiz-q">
                    <span className="q-tag">M{q.module} · {q.kind}</span>
                    <strong>
                      {idx + 1}. {q.question}
                    </strong>
                  </div>
                  {q.code && <CodeBlock code={q.code} lang={language} />}
                  <div className="quiz-options">
                    {q.options.map((opt, oi) => {
                      const chosen = picks[q.id] === oi;
                      const stateCls = r
                        ? oi === r.expected
                          ? "opt-right"
                          : chosen
                            ? "opt-wrong"
                            : ""
                        : chosen
                          ? "opt-picked"
                          : "";
                      return (
                        <button
                          type="button"
                          key={oi}
                          className={"quiz-opt " + stateCls}
                          onClick={() =>
                            !graded && setPicks((prev) => ({ ...prev, [q.id]: oi }))
                          }
                        >
                          <span className="opt-key">{String.fromCharCode(65 + oi)}</span>
                          <span>{opt}</span>
                        </button>
                      );
                    })}
                  </div>
                  {r && (
                    <div className={"quiz-exp " + (r.correct ? "ok" : "bad")}>
                      {r.correct ? <CheckCircle2 /> : <XCircle />}
                      <span>{r.explanation}</span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
        <div className="modal-foot">
          {graded ? (
            <>
              <strong className={graded.passed ? "ok mono" : "bad mono"}>
                Score: {graded.score}/{graded.total} (
                {Math.round((graded.score / graded.total) * 100)}%)
              </strong>
              <span className="fill" />
              <button className="primary" onClick={() => load.mutate()}>
                <Zap /> Next 5 Questions
              </button>
            </>
          ) : (
            <>
              <small className="fill">
                Answer all {questions.length} questions before 0:00
              </small>
              <button
                className="primary"
                disabled={!allPicked || grade.isPending}
                onClick={() => grade.mutate()}
              >
                {grade.isPending ? "Grading…" : "Submit Pop-Quiz"}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export function SprintLauncher({
  language,
  progress,
  now,
}: {
  language: Language;
  languageName: string;
  progress?: Progress;
  now: number;
}) {
  const start = useMutation({
    mutationFn: (days: 2 | 3 | 5) =>
      api("POST /api/sprints/start", { language, days, sync_desktop: true }),
    onSuccess: refresh,
  });

  const active =
    progress?.active_sprint && progress.active_sprint.language === language
      ? progress.active_sprint
      : null;
  const remMs = active ? Math.max(0, Date.parse(active.ends_at) - now) : 0;
  const remH = Math.floor(remMs / 3600000);
  const remM = Math.floor((remMs % 3600000) / 60000);

  return (
    <div className="sprint-strip">
      {active ? (
        <div className="sprint-active-line">
          <Flame className="gold-icon" />
          <span className="mono gold-text">
            {active.days}d SPRINT · {remH}h {remM}m LEFT
          </span>
        </div>
      ) : (
        <small className="muted-label">HARDCORE SPRINT DEADLINES</small>
      )}
      <div className="row gap-xs">
        <button
          className="ghost micro accent-text"
          title="Start 48-hour Blitz sprint"
          disabled={start.isPending}
          onClick={() => start.mutate(2)}
        >
          48h Blitz
        </button>
        <span className="dot-sep">·</span>
        <button
          className="ghost micro"
          title="Start 72-hour Mastery sprint"
          disabled={start.isPending}
          onClick={() => start.mutate(3)}
        >
          72h
        </button>
        <span className="dot-sep">·</span>
        <button
          className="ghost micro"
          title="Start 5-day Complete Encyclopedia sprint"
          disabled={start.isPending}
          onClick={() => start.mutate(5)}
        >
          5d Full
        </button>
      </div>
      {start.data && (
        <small className="ok">
          {start.data.created} deadlines armed
          {start.data.desktop_synced ? " · HUD synced" : ""}
        </small>
      )}
      {start.error && <small className="bad">{start.error.message}</small>}
    </div>
  );
}

export function useNow() {
  const [now, tick] = useState(Date.now);
  useEffect(() => {
    const id = setInterval(() => tick(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);
  return now;
}

export function Deadlines({
  progress,
  now,
}: {
  progress?: Progress;
  now: number;
}) {
  const del = useMutation({
    mutationFn: (id: string) => api("DELETE /api/deadlines", { id }),
    onSuccess: refresh,
  });
  const active = progress?.deadlines.filter((d) => !d.completed_at) ?? [];
  if (!active.length) return <small>No active deadlines.</small>;
  return (
    <div className="deadline-list">
      {active.map((d) => {
        const gap = Date.parse(d.due_at) - now;
        const hrs = Math.floor(Math.abs(gap) / 3600000);
        const mins = Math.floor((Math.abs(gap) % 3600000) / 60000);
        return (
          <div className={"deadline-row " + (gap < 86400000 ? "urgent-row" : "")} key={d.id}>
            <div className="row gap-sm">
              <span className="fill deadline-title">
                <span className="mono gold-text">
                  {gap < 0 ? `-${hrs}h${mins}m` : `${hrs}h${mins}m`}
                </span>{" "}
                {d.title}
              </span>
              <button
                title="Remove deadline"
                className="ghost icon-only micro"
                disabled={del.isPending}
                onClick={() => del.mutate(d.id)}
              >
                <Trash2 />
              </button>
            </div>
            <small>{new Date(d.due_at).toLocaleString()}</small>
          </div>
        );
      })}
    </div>
  );
}

export function Clock({
  minutes,
  end,
  start,
  now,
  exam,
  onExpire,
}: {
  minutes: number;
  end?: number;
  start: (end: number) => void;
  now: number;
  exam: boolean;
  onExpire?: () => void;
}) {
  const left = end ? Math.max(0, Math.ceil((end - now) / 1000)) : minutes * 60;
  const firedRef = useRef<number | undefined>(undefined);
  useEffect(() => {
    if (end && left === 0 && firedRef.current !== end) {
      firedRef.current = end;
      onExpire?.();
    }
  }, [end, left, onExpire]);
  return (
    <div className={"clock-inline " + (left <= 60 ? "urgent" : "")}>
      <strong className="doto clock-digits">
        {String(Math.floor(left / 60)).padStart(2, "0")}:
        {String(left % 60).padStart(2, "0")}
      </strong>
      {!left && <small className="bad mono">UP</small>}
      {exam ? (
        <button
          className="ghost micro"
          disabled={!!end && !!left}
          onClick={() => start(Date.now() + minutes * 60000)}
        >
          {end ? "Restart" : "Start"}
        </button>
      ) : (
        <span className="timer-presets">
          {[3, 7, 15, 30].map((n) => (
            <button
              key={n}
              className="ghost micro"
              onClick={() => start(Date.now() + n * 60000)}
            >
              {n}m
            </button>
          ))}
          <button className="ghost icon-only micro" title="Reset timer" onClick={() => start(0)}>
            <RotateCcw />
          </button>
        </span>
      )}
    </div>
  );
}

const preset = "let x = 2 + 3 * 4; print x;";
function tree(node: AstNode, depth = 0): string {
  return (
    "  ".repeat(depth) +
    node.kind +
    " " +
    (node.value ?? "") +
    "\n" +
    node.children.map((child) => tree(child, depth + 1)).join("")
  );
}

export function Pipeline() {
  const [source, set] = useState(preset);
  const run = useMutation({
    mutationFn: () => api("POST /api/pipeline", { source }),
  });
  const d = run.data;
  return (
    <section className="grow scroll pad-lg">
      <div className="row gap-sm">
        <h1 className="fill">Pipeline Lab</h1>
        <button className="ghost" onClick={() => { set(preset); run.reset(); }}>
          Preset
        </button>
        <button className="primary" disabled={run.isPending} onClick={() => run.mutate()}>
          Run pipeline
        </button>
      </div>
      <input
        className="line-input full-w"
        aria-label="PhantomLang source"
        value={source}
        onChange={(e) => {
          set(e.target.value);
          run.reset();
        }}
      />
      {run.error?.message}
      {d?.diagnostics.map((x, i) => (
        <p key={i} className="bad">
          {x.line}:{x.col} {x.message}
        </p>
      ))}
      <div className="pipeline-grid">
        {Object.entries({
          Tokens: d?.tokens.map((t) => t.kind + "  " + t.text).join("\n"),
          AST: d?.ast && tree(d.ast),
          Bytecode: d?.bytecode
            .map((b, i) => i + "  " + b.op + " " + (b.arg ?? ""))
            .join("\n"),
          "VM Trace": d?.trace
            .map((t) => t.pc + "  [" + t.stack.join(", ") + "] " + JSON.stringify(t.locals))
            .join("\n"),
          "x86-64 ASM": d?.assembly,
        }).map(([title, value], i) => (
          <section key={title} className="pipe-stage">
            <h3 className="section-eyebrow">0{i + 1} · {title}</h3>
            <pre className="diagram-pre">{value || "—"}</pre>
          </section>
        ))}
      </div>
      <h3 className="section-eyebrow">Output</h3>
      <pre className="diagram-pre">{d?.stdout || "—"}</pre>
    </section>
  );
}

export function Sensei({
  draft,
  close,
  prompt,
  lectureTitle,
  lectureMd,
  highlightQuote,
  clearHighlight,
  onLoadCode,
}: {
  draft: Draft;
  close: () => void;
  prompt?: string;
  lectureTitle?: string;
  lectureMd?: string;
  highlightQuote?: string;
  clearHighlight?: () => void;
  onLoadCode?: (code: string) => void;
}) {
  const [question, set] = useState("");
  const [history, setHistory] = useState<(ChatTurn & { meta?: string })[]>([]);
  const [showCfg, setShowCfg] = useState(false);
  const [showBooks, setShowBooks] = useState(false);
  const [socratic, setSocratic] = useState(true);
  const [customDrill, setCustomDrill] = useState<CustomDrill | null>(null);

  const aiStatus = useQuery({
    queryKey: ["ai-status"],
    queryFn: ({ signal }) => api("GET /api/ai/status", undefined, signal),
  });

  const libQuery = useQuery({
    queryKey: ["library-status"],
    queryFn: ({ signal }) => api("GET /api/library", undefined, signal),
  });

  const reindexMut = useMutation({
    mutationFn: () => api("POST /api/library/reindex", {}),
    onSuccess: (res) => client.setQueryData(["library-status"], res),
  });

  const drillMut = useMutation({
    mutationFn: () =>
      api("POST /api/ai/custom-drill", { language: draft.language }),
    onSuccess: (res) => setCustomDrill(res),
  });

  const [provider, setProvider] = useState<"ollama" | "openai">("ollama");
  const [endpoint, setEndpoint] = useState("http://127.0.0.1:11434");
  const [model, setModel] = useState("qwen3-coder:latest");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (aiStatus.data) {
      setProvider(aiStatus.data.provider);
      setEndpoint(aiStatus.data.endpoint);
      setModel(aiStatus.data.model);
    }
  }, [aiStatus.data]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [history]);

  const saveCfg = useMutation({
    mutationFn: () => api("POST /api/ai/config", { provider, endpoint, model }),
    onSuccess: (res) => {
      client.setQueryData(["ai-status"], res);
      if (res.connected) setShowCfg(false);
    },
  });

  const ask = useMutation({
    mutationFn: async (opts: {
      choice: "chat" | "explain" | "review" | 1 | 2 | 3;
      customQuestion?: string;
    }) => {
      const qRaw = (opts.customQuestion ?? question).trim();
      const qWithHighlight = highlightQuote
        ? `Highlighted passage from lecture:\n> ${highlightQuote}\n\nQuestion: ${qRaw || "Explain this highlighted passage simply with an example."}`
        : qRaw;
      const { language, source, stderr, diagnostics } = draft;
      const cleanHist: ChatTurn[] = history.map(({ role, content }) => ({ role, content }));
      const res = await api("POST /api/sensei", {
        language,
        source,
        stderr,
        diagnostics,
        lecture_title: lectureTitle,
        lecture_md: lectureMd,
        history: cleanHist,
        socratic,
        question: [prompt, qWithHighlight].filter(Boolean).join("\n"),
        ...(typeof opts.choice === "number"
          ? { mode: "hint", tier: opts.choice }
          : { mode: opts.choice }),
      });
      return { res, userLabel: qRaw || (highlightQuote ? `Explain: "${highlightQuote.slice(0, 80)}…"` : String(opts.choice)) };
    },
    onSuccess: ({ res, userLabel }) => {
      setHistory((prev) => [
        ...prev,
        { role: "user", content: userLabel },
        {
          role: "assistant",
          content: res.answer,
          meta:
            res.provider === "fallback"
              ? "Offline Fallback"
              : `${res.provider.toUpperCase()} · ${res.model}`,
        },
      ]);
      set("");
      clearHighlight?.();
    },
  });

  const st = aiStatus.data;

  return (
    <aside className="drawer column">
      <div className="drawer-head">
        <Sparkles className="gold-icon" />
        <span className="drawer-title fill">Local AI Tutor</span>
        <span className={"ai-status " + (st?.connected ? "ok" : "bad")} title={st?.hint}>
          ● {st?.connected ? st.model : "Offline"}
        </span>
        <button
          className="ghost micro"
          title="Socratic Coach: asks guiding questions before revealing code"
          aria-pressed={socratic}
          onClick={() => setSocratic((v) => !v)}
        >
          <GraduationCap /> Socratic
        </button>
        <button
          className="ghost icon-only"
          title="Personal Books Library (RAG)"
          aria-pressed={showBooks}
          onClick={() => {
            setShowBooks((v) => !v);
            setShowCfg(false);
          }}
        >
          <BookOpen />
        </button>
        <button
          className="ghost icon-only"
          title="Configure Local AI"
          aria-pressed={showCfg}
          onClick={() => {
            setShowCfg(!showCfg);
            setShowBooks(false);
          }}
        >
          <Settings2 />
        </button>
        <button className="ghost icon-only" title="Close" onClick={close}>
          <X />
        </button>
      </div>

      {showBooks && (
        <div className="drawer-sub col-gap">
          <div className="row gap-sm">
            <small className="gold-text mono fill">PERSONAL BOOKS LIBRARY</small>
            <button
              className="ghost micro"
              disabled={reindexMut.isPending}
              onClick={() => reindexMut.mutate()}
            >
              <RefreshCw /> {reindexMut.isPending ? "Indexing…" : "Reindex"}
            </button>
          </div>
          <small className="muted-copy mono">
            Drop PDF / MD / TXT books into: {libQuery.data?.library_dir ?? "~/PhantomForge/library"}
          </small>
          <small className="ok mono">
            {libQuery.data?.book_count ?? 0} book(s) indexed · {libQuery.data?.total_chunks ?? 0} searchable chunks
          </small>
          {libQuery.data?.books.map((b) => (
            <small key={b.folder + b.filename} className="muted-copy">
              • {b.folder ? `${b.folder}/` : ""}{b.filename} ({b.chunks} chunks)
            </small>
          ))}
        </div>
      )}

      {showCfg && (
        <div className="drawer-sub col-gap">
          <select
            className="line-input"
            aria-label="Local AI Provider"
            value={provider}
            onChange={(e) => {
              const next = e.target.value as "ollama" | "openai";
              setProvider(next);
              setEndpoint(
                next === "ollama" ? "http://127.0.0.1:11434" : "http://127.0.0.1:8080/v1",
              );
            }}
          >
            <option value="ollama">Ollama (Local)</option>
            <option value="openai">OpenAI-Compatible (llama.cpp / LM Studio)</option>
          </select>
          <input
            className="line-input"
            aria-label="Loopback endpoint"
            placeholder="http://127.0.0.1:11434"
            value={endpoint}
            onChange={(e) => setEndpoint(e.target.value)}
          />
          {st?.models.length ? (
            <select
              className="line-input"
              aria-label="Installed local models"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            >
              {st.models.map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          ) : (
            <input
              className="line-input"
              aria-label="Local model name"
              placeholder="qwen3-coder:latest or qwen2.5-coder:7b"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            />
          )}
          <button
            className="primary"
            disabled={saveCfg.isPending}
            onClick={() => saveCfg.mutate()}
          >
            {saveCfg.isPending ? "Testing…" : "Connect & Test"}
          </button>
          {st?.hint && <small className="muted-copy">{st.hint}</small>}
          {saveCfg.error && <small className="bad">{saveCfg.error.message}</small>}
        </div>
      )}

      {lectureTitle && (
        <div className="context-strip">
          <small>Context · <strong>{lectureTitle}</strong></small>
        </div>
      )}

      {highlightQuote && (
        <div className="quote-strip">
          <div className="row gap-sm">
            <small className="gold-text fill">HIGHLIGHTED PASSAGE</small>
            <button className="ghost icon-only micro" onClick={clearHighlight}>
              <X />
            </button>
          </div>
          <p className="quote-preview">&ldquo;{highlightQuote}&rdquo;</p>
          <div className="row gap-sm">
            <button
              className="ghost micro accent-text"
              disabled={ask.isPending}
              onClick={() =>
                ask.mutate({
                  choice: "chat",
                  customQuestion: "Explain this highlighted passage step-by-step with a concrete example.",
                })
              }
            >
              Explain this passage
            </button>
            <button
              className="ghost micro"
              disabled={ask.isPending}
              onClick={() =>
                ask.mutate({
                  choice: "chat",
                  customQuestion: "Give me a tricky edge-case or bug related to this highlighted passage.",
                })
              }
            >
              Show edge-case bug
            </button>
          </div>
        </div>
      )}

      <div className="grow scroll drawer-body col-gap">
        <div className="row gap-xs" style={{ flexWrap: "wrap" }}>
          <button
            className="ghost micro accent-text"
            disabled={drillMut.isPending}
            onClick={() => drillMut.mutate()}
            title="Synthesize a custom repair drill targeting your recent compiler errors & weak spots"
          >
            <Wrench /> {drillMut.isPending ? "Generating Drill…" : "Drill My Mistakes"}
          </button>
          <small className="muted-copy">
            {socratic ? "Socratic Coach ON" : "Direct Answers"}
            {(libQuery.data?.book_count ?? 0) > 0
              ? ` · ${libQuery.data?.book_count} books linked`
              : ""}
          </small>
        </div>

        {customDrill && (
          <div className="quote-strip col-gap">
            <div className="row gap-sm">
              <small className="gold-text mono fill">CUSTOM MISTAKE DRILL · {customDrill.topic}</small>
              <button className="ghost icon-only micro" onClick={() => setCustomDrill(null)}>
                <X />
              </button>
            </div>
            <strong>{customDrill.title}</strong>
            <small className="muted-copy">Based on: {customDrill.based_on}</small>
            <p className="quote-preview">{customDrill.prompt_md}</p>
            <small className="muted-copy">Expected stdout: <code className="inline-code">{customDrill.expected_stdout.trim()}</code></small>
            <div className="row gap-sm">
              {onLoadCode && (
                <button
                  className="primary micro"
                  onClick={() => onLoadCode(customDrill.broken_code)}
                >
                  <Code2 /> Load Broken Code
                </button>
              )}
              <small className="muted-copy">Hint: {customDrill.hint}</small>
            </div>
          </div>
        )}

        {!history.length && (
          <div className="col-gap">
            <p className="muted-copy">
              Your personal CS Professor &amp; Principal Engineer coach. Highlight any line in the lecture, or pick a teaching mode:
            </p>
            <div className="chip-row">
              <button
                className="ghost micro accent-text"
                disabled={ask.isPending}
                onClick={() =>
                  ask.mutate({
                    choice: "chat",
                    customQuestion:
                      "Teach me this chapter slowly from absolute zero as my computer science teacher. Start with a plain-English analogy, draw a step-by-step ASCII RAM/memory diagram, and explain how it works under the hood without skipping any step.",
                  })
                }
              >
                Teach slowly from zero
              </button>
              <button
                className="ghost micro"
                disabled={ask.isPending}
                onClick={() =>
                  ask.mutate({
                    choice: "chat",
                    customQuestion:
                      "Trace my current editor code line by line in a table (Line | Variables & Memory State | Why) so I can see exactly what the machine does at every step.",
                  })
                }
              >
                Trace line-by-line
              </button>
              <button
                className="ghost micro"
                disabled={ask.isPending}
                onClick={() =>
                  ask.mutate({
                    choice: "chat",
                    customQuestion:
                      "Act as a principal software engineer teaching me logical thinking. Walk me through how to break this chapter's problem down BEFORE coding: inputs, invariants, edge cases, and step-by-step reasoning.",
                  })
                }
              >
                Train my logic
              </button>
              <button
                className="ghost micro"
                disabled={ask.isPending}
                onClick={() =>
                  ask.mutate({
                    choice: "chat",
                    customQuestion:
                      "Give me a small, real-world mini feature to build from scratch using this chapter's concepts — with Level 1 (core), Level 2 (edge cases), and Level 3 (engineer polish) specs, without spoiling the solution.",
                  })
                }
              >
                Mini build challenge
              </button>
              <button
                className="ghost micro"
                disabled={ask.isPending}
                onClick={() =>
                  ask.mutate({
                    choice: "chat",
                    customQuestion:
                      "Quiz me with one tricky predict-the-output or logic-debugging question from this lecture, wait for my reasoning, and then grade how I thought through it.",
                  })
                }
              >
                Quiz my logic
              </button>
              <button className="ghost micro" disabled={ask.isPending} onClick={() => ask.mutate({ choice: "explain" })}>
                Explain Error
              </button>
              <button className="ghost micro" disabled={ask.isPending} onClick={() => ask.mutate({ choice: "review" })}>
                Code Review
              </button>
              {([1, 2, 3] as const).map((t) => (
                <button key={t} className="ghost micro" disabled={ask.isPending} onClick={() => ask.mutate({ choice: t })}>
                  Hint T{t}
                </button>
              ))}
            </div>
          </div>
        )}

        {history.map((turn, i) => (
          <div key={i} className={"chat-turn " + turn.role}>
            <small className="chat-meta">
              {turn.role === "user" ? "You" : turn.meta ?? "Local AI"}
            </small>
            {turn.role === "assistant" ? (
              <Reader text={turn.content} onLoadCode={onLoadCode} />
            ) : (
              <p>{turn.content}</p>
            )}
          </div>
        ))}
        {ask.isPending && <small className="gold-text pulse">Local AI thinking…</small>}
        {ask.error && <small className="bad">{ask.error.message}</small>}
        <div ref={endRef} />
      </div>

      <form
        className="chat-composer"
        onSubmit={(e) => {
          e.preventDefault();
          if ((!question.trim() && !highlightQuote) || ask.isPending) return;
          ask.mutate({ choice: "chat" });
        }}
      >
        <textarea
          rows={2}
          placeholder={
            highlightQuote
              ? "Ask about the highlighted passage…"
              : lectureTitle
                ? `Ask about ${lectureTitle}…`
                : "Ask Local AI about your code…"
          }
          value={question}
          onChange={(e) => set(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              if ((question.trim() || highlightQuote) && !ask.isPending) {
                ask.mutate({ choice: "chat" });
              }
            }
          }}
        />
        <div className="row gap-sm">
          {history.length > 0 && (
            <button type="button" className="ghost micro" onClick={() => setHistory([])}>
              Clear
            </button>
          )}
          <span className="fill" />
          <button
            type="submit"
            className="primary micro"
            disabled={(!question.trim() && !highlightQuote) || ask.isPending}
          >
            <Send /> Ask
          </button>
        </div>
      </form>
    </aside>
  );
}
