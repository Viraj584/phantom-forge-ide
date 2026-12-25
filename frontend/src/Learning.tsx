import { useState, useEffect, useRef } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import Markdown from "react-markdown";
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
  BookOpenCheck,
} from "lucide-react";
import { api, client, refresh } from "./api";
import type {
  AstNode,
  BuiltinRef,
  ChatTurn,
  Language,
  PopQuizQuestion,
  Progress,
  QuizGradeResult,
  QuizQuestion,
} from "../../shared/api-types";
import type { Draft } from "./Editor";

export function Reader({ text }: { text: string }) {
  return (
    <article>
      <Markdown
        allowedElements={[
          "p",
          "h1",
          "h2",
          "h3",
          "h4",
          "ul",
          "ol",
          "li",
          "strong",
          "em",
          "pre",
          "code",
          "blockquote",
          "hr",
          "br",
        ]}
        unwrapDisallowed
      >
        {text}
      </Markdown>
    </article>
  );
}

export function BuiltinsTable({ builtins }: { builtins?: BuiltinRef[] }) {
  if (!builtins?.length) return null;
  return (
    <section className="builtins-box">
      <div className="bar">
        <h3>Official Docs API Batch · {builtins.length} Functions / Primitives</h3>
      </div>
      <div className="table-wrap">
        <table className="ref-table">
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
                <td><code>{b.name}</code></td>
                <td><code>{b.signature}</code></td>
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
    <section className="quiz-box">
      <div className="bar">
        <BookOpenCheck />
        <h3 className="fill">Checkpoint Test · {questions.length} Questions</h3>
        {graded && (
          <strong className={graded.passed ? "ok" : "bad"}>
            {graded.score}/{graded.total} {graded.passed ? "PASSED ✓" : "RETRY"}
          </strong>
        )}
      </div>
      <div className="col-gap pad-sm">
        {questions.map((q, idx) => {
          const r = graded?.results.find((x) => x.question_id === q.id);
          return (
            <div className="quiz-card" key={q.id}>
              <div className="row gap-sm">
                <span className="pill">{q.kind.toUpperCase()}</span>
                <strong>
                  Q{idx + 1}. {q.question}
                </strong>
              </div>
              {q.code && <pre className="quiz-code">{q.code}</pre>}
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
                      <small>{String.fromCharCode(65 + oi)}</small>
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
        <div className="row gap-sm">
          <button
            className="primary"
            disabled={!allPicked || submit.isPending}
            onClick={() => submit.mutate()}
          >
            {submit.isPending ? "Grading…" : "Grade Checkpoint Quiz"}
          </button>
          {graded && (
            <button
              onClick={() => {
                setPicks({});
                setGraded(null);
              }}
            >
              Retake
            </button>
          )}
          {graded?.lesson_completed && (
            <small className="ok">Lesson automatically marked Complete!</small>
          )}
          {submit.error && <small className="bad">{submit.error.message}</small>}
        </div>
      </div>
    </section>
  );
}

export function PopQuizModal({
  language,
  languageName,
  close,
}: {
  language: Language;
  languageName: string;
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
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card">
        <div className="bar">
          <Zap />
          <h3 className="fill">
            Rapid Pop-Quiz · {languageName} ({questions.length} Questions)
          </h3>
          <span className={"clock " + (left <= 45 ? "urgent" : "")}>
            <Timer />{" "}
            <strong>
              {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}
            </strong>
          </span>
          <button onClick={close}>Close</button>
        </div>
        <div className="pad scroll col-gap">
          {load.isPending && <p>Generating rapid-fire test from curriculum…</p>}
          {load.error && <p className="bad">{load.error.message}</p>}
          {questions.map((q, idx) => {
            const r = graded?.results.find((x) => x.question_id === q.id);
            return (
              <div className="quiz-card" key={q.id}>
                <div className="row gap-sm wrap">
                  <span className="pill">M{q.module}</span>
                  <span className="pill">{q.kind.toUpperCase()}</span>
                  <strong>
                    Q{idx + 1}. {q.question}
                  </strong>
                </div>
                {q.code && <pre className="quiz-code">{q.code}</pre>}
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
                        <small>{String.fromCharCode(65 + oi)}</small>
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
        <div className="bar">
          {graded ? (
            <>
              <strong className={graded.passed ? "ok" : "bad"}>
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
                Answer all {questions.length} questions before the clock hits 0:00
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
  languageName,
  progress,
  now,
}: {
  language: Language;
  languageName: string;
  progress?: Progress;
  now: number;
}) {
  const start = useMutation({
    mutationFn: (days: 2 | 3) =>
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
    <div className="sprint-box">
      <div className="row gap-sm">
        <Flame className="hot-icon" />
        <h3 className="fill">Hardcore Sprint · {languageName}</h3>
      </div>
      {active ? (
        <div className="calling sprint-live">
          <strong>
            {active.days}-DAY ACTIVE · {remH}h {remM}m LEFT
          </strong>
          <small>
            Final Boss Cutoff: {new Date(active.ends_at).toLocaleString()}
          </small>
        </div>
      ) : (
        <small>Lock in a 48h or 72h mastery deadline cascade + P5R HUD sync:</small>
      )}
      <div className="row gap-sm">
        <button
          className="primary fill"
          disabled={start.isPending}
          onClick={() => start.mutate(2)}
        >
          48h Blitz (2d)
        </button>
        <button
          className="fill"
          disabled={start.isPending}
          onClick={() => start.mutate(3)}
        >
          72h Mastery (3d)
        </button>
      </div>
      {start.data && (
        <small className="ok">
          {start.data.created} hardcore deadlines armed
          {start.data.desktop_synced ? " · P5R HUD synced!" : ""}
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
    <div className="col-gap">
      {active.map((d) => {
        const gap = Date.parse(d.due_at) - now;
        const hrs = Math.floor(Math.abs(gap) / 3600000);
        const mins = Math.floor((Math.abs(gap) % 3600000) / 60000);
        return (
          <div className={gap < 86400000 ? "calling deadline-item" : "pad-sm deadline-item"} key={d.id}>
            <div className="row gap-sm">
              <strong className="fill">
                {gap < 0 ? `OVERDUE ${hrs}h ${mins}m · ` : `${hrs}h ${mins}m · `}
                {d.title}
              </strong>
              <button
                title="Remove deadline"
                className="icon-btn"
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
}: {
  minutes: number;
  end?: number;
  start: (end: number) => void;
  now: number;
  exam: boolean;
}) {
  const left = end ? Math.max(0, Math.ceil((end - now) / 1000)) : minutes * 60;
  return (
    <div className={"bar clock " + (left <= 60 ? "urgent" : "")}>
      <Timer />
      <strong>
        {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}
      </strong>
      {!left && "Time up"}
      {exam ? (
        <button
          disabled={!!end && !!left}
          onClick={() => start(Date.now() + minutes * 60000)}
        >
          {end ? "Restart exam" : "Start exam"}
        </button>
      ) : (
        <>
          {[3, 7, 15, 30].map((n) => (
            <button key={n} onClick={() => start(Date.now() + n * 60000)}>
              {n}m
            </button>
          ))}
          <button title="Reset sprint" onClick={() => start(0)}>
            <RotateCcw />
          </button>
        </>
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
    <section className="grow scroll pad">
      <h1>Pipeline Lab</h1>
      <div className="bar">
        <input
          className="fill"
          aria-label="PhantomLang source"
          value={source}
          onChange={(e) => {
            set(e.target.value);
            run.reset();
          }}
        />
        <button
          onClick={() => {
            set(preset);
            run.reset();
          }}
        >
          Preset
        </button>
        <button
          className="primary"
          disabled={run.isPending}
          onClick={() => run.mutate()}
        >
          Run pipeline
        </button>
      </div>
      {run.error?.message}
      {d?.diagnostics.map((x, i) => (
        <p key={i}>
          {x.line}:{x.col} {x.message}
        </p>
      ))}
      <div className="pipeline">
        {Object.entries({
          Tokens: d?.tokens.map((t) => t.kind + "  " + t.text).join("\n"),
          AST: d?.ast && tree(d.ast),
          Bytecode: d?.bytecode
            .map((b, i) => i + "  " + b.op + " " + (b.arg ?? ""))
            .join("\n"),
          "VM Trace": d?.trace
            .map(
              (t) =>
                t.pc +
                "  [" +
                t.stack.join(", ") +
                "] " +
                JSON.stringify(t.locals),
            )
            .join("\n"),
          "x86-64 ASM": d?.assembly,
        }).map(([title, value], i) => (
          <section key={title}>
            <h3>
              0{i + 1}　{title}
            </h3>
            <pre>{value || "—"}</pre>
          </section>
        ))}
      </div>
      <h3>Output</h3>
      <pre>{d?.stdout}</pre>
    </section>
  );
}

export function Sensei({
  draft,
  close,
  prompt,
  lectureTitle,
  lectureMd,
}: {
  draft: Draft;
  close: () => void;
  prompt?: string;
  lectureTitle?: string;
  lectureMd?: string;
}) {
  const [question, set] = useState("");
  const [history, setHistory] = useState<
    (ChatTurn & { meta?: string })[]
  >([]);
  const [showCfg, setShowCfg] = useState(false);

  const aiStatus = useQuery({
    queryKey: ["ai-status"],
    queryFn: ({ signal }) => api("GET /api/ai/status", undefined, signal),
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
    mutationFn: () =>
      api("POST /api/ai/config", { provider, endpoint, model }),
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
      const qText = (opts.customQuestion ?? question).trim();
      const { language, source, stderr, diagnostics } = draft;
      const cleanHist: ChatTurn[] = history.map(({ role, content }) => ({
        role,
        content,
      }));
      const res = await api("POST /api/sensei", {
        language,
        source,
        stderr,
        diagnostics,
        lecture_title: lectureTitle,
        lecture_md: lectureMd,
        history: cleanHist,
        question: [prompt, qText].filter(Boolean).join("\n"),
        ...(typeof opts.choice === "number"
          ? { mode: "hint", tier: opts.choice }
          : { mode: opts.choice }),
      });
      return { res, userLabel: qText || String(opts.choice) };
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
    },
  });

  const st = aiStatus.data;

  return (
    <aside className="sensei column">
      <div className="bar">
        <Sparkles />
        <h3 className="fill">AI Sensei</h3>
        <span
          className={"ai-dot " + (st?.connected ? "ok" : "bad")}
          title={st?.hint ?? "Local model status"}
        >
          ● {st?.connected ? st.model : "Offline"}
        </span>
        <button
          title="Configure Local AI Model"
          aria-pressed={showCfg}
          onClick={() => setShowCfg(!showCfg)}
        >
          <Settings2 />
        </button>
        <button onClick={close}>Close</button>
      </div>

      {showCfg && (
        <div className="pad-sm ai-cfg col-gap">
          <div className="row gap-sm">
            <select
              aria-label="Local AI Provider"
              value={provider}
              onChange={(e) => {
                const next = e.target.value as "ollama" | "openai";
                setProvider(next);
                setEndpoint(
                  next === "ollama"
                    ? "http://127.0.0.1:11434"
                    : "http://127.0.0.1:8080/v1",
                );
              }}
            >
              <option value="ollama">Ollama (Local)</option>
              <option value="openai">OpenAI-Compatible (llama.cpp / LM Studio)</option>
            </select>
          </div>
          <input
            aria-label="Loopback endpoint"
            placeholder="http://127.0.0.1:11434"
            value={endpoint}
            onChange={(e) => setEndpoint(e.target.value)}
          />
          {st?.models.length ? (
            <select
              aria-label="Installed local models"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            >
              {st.models.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          ) : (
            <input
              aria-label="Local model name"
              placeholder="qwen3-coder:latest or qwen2.5-coder:7b"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            />
          )}
          <div className="row gap-sm">
            <button
              className="primary fill"
              disabled={saveCfg.isPending}
              onClick={() => saveCfg.mutate()}
            >
              {saveCfg.isPending ? "Testing…" : "Connect & Test Local AI"}
            </button>
          </div>
          {st?.hint && <small>{st.hint}</small>}
          {saveCfg.error && <small className="bad">{saveCfg.error.message}</small>}
        </div>
      )}

      {lectureTitle && (
        <div className="lecture-pill">
          <small>Context attached: <strong>{lectureTitle}</strong></small>
        </div>
      )}

      <div className="grow scroll pad-sm col-gap chat-feed">
        {!history.length && (
          <div className="col-gap">
            <small>
              Ask anything about{" "}
              <strong>{lectureTitle ?? "your current code"}</strong> — connects
              directly to your local Ollama / llama.cpp model with instant
              offline fallback.
            </small>
            <div className="row gap-sm wrap">
              <button
                disabled={ask.isPending}
                onClick={() =>
                  ask.mutate({
                    choice: "chat",
                    customQuestion:
                      "Explain this lecture simply with a step-by-step memory diagram and one fresh example.",
                  })
                }
              >
                Explain lecture simply
              </button>
              <button
                disabled={ask.isPending}
                onClick={() =>
                  ask.mutate({
                    choice: "chat",
                    customQuestion:
                      "Give me a tricky bug example from this lecture and explain how to fix it.",
                  })
                }
              >
                Give tricky bug example
              </button>
              <button
                disabled={ask.isPending}
                onClick={() => ask.mutate({ choice: "explain" })}
              >
                Explain Error
              </button>
              <button
                disabled={ask.isPending}
                onClick={() => ask.mutate({ choice: "review" })}
              >
                Code Review
              </button>
              {([1, 2, 3] as const).map((t) => (
                <button
                  key={t}
                  disabled={ask.isPending}
                  onClick={() => ask.mutate({ choice: t })}
                >
                  Hint T{t}
                </button>
              ))}
            </div>
          </div>
        )}

        {history.map((turn, i) => (
          <div key={i} className={"chat-msg " + turn.role}>
            <small>
              {turn.role === "user" ? "You" : turn.meta ?? "AI Sensei"}
            </small>
            {turn.role === "assistant" ? (
              <Reader text={turn.content} />
            ) : (
              <p>{turn.content}</p>
            )}
          </div>
        ))}
        {ask.isPending && <small>Local model thinking…</small>}
        {ask.error && <small className="bad">{ask.error.message}</small>}
        <div ref={endRef} />
      </div>

      <form
        className="chat-input"
        onSubmit={(e) => {
          e.preventDefault();
          if (!question.trim() || ask.isPending) return;
          ask.mutate({ choice: "chat" });
        }}
      >
        <textarea
          rows={2}
          placeholder={
            lectureTitle
              ? `Ask about ${lectureTitle}…`
              : "Ask local AI about your code or lecture…"
          }
          value={question}
          onChange={(e) => set(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              if (question.trim() && !ask.isPending)
                ask.mutate({ choice: "chat" });
            }
          }}
        />
        <div className="row gap-sm">
          {history.length > 0 && (
            <button
              type="button"
              onClick={() => setHistory([])}
            >
              Clear
            </button>
          )}
          <span className="fill" />
          <button
            type="submit"
            className="primary"
            disabled={!question.trim() || ask.isPending}
          >
            <Send /> Ask Local AI
          </button>
        </div>
      </form>
    </aside>
  );
}
