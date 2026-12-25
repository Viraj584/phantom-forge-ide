import { useState, useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import Markdown from "react-markdown";
import { Timer, RotateCcw } from "lucide-react";
import { api } from "./api";
import type { AstNode, Progress } from "../../shared/api-types";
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
  return progress?.deadlines
    .filter((d) => !d.completed_at)
    .map((d) => {
      const gap = Date.parse(d.due_at) - now;
      return (
        <div className={gap < 86400000 ? "calling" : "pad"} key={d.id}>
          {gap < 0 ? "Overdue · " : ""}
          {d.title}
          <br />
          <small>{new Date(d.due_at).toLocaleString()}</small>
        </div>
      );
    });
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
          {[3, 7, 15].map((n) => (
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
}: {
  draft: Draft;
  close: () => void;
  prompt?: string;
}) {
  const [question, set] = useState("");
  const ask = useMutation({
    mutationFn: (choice: "explain" | "review" | 1 | 2 | 3) => {
      const { language, source, stderr, diagnostics } = draft;
      return api("POST /api/sensei", {
        language,
        source,
        stderr,
        diagnostics,
        question: [prompt, question].filter(Boolean).join("\n"),
        ...(typeof choice === "number"
          ? { mode: "hint", tier: choice }
          : { mode: choice }),
      });
    },
  });
  return (
    <aside className="sensei">
      <div className="bar">
        <h3 className="fill">AI Sensei</h3>
        <button onClick={close}>Close</button>
      </div>
      <div className="pad">
        <small>
          Local model · Sends current code and diagnostics on request
        </small>
        <textarea
          placeholder="Optional question"
          value={question}
          onChange={(e) => set(e.target.value)}
        />
        <fieldset disabled={ask.isPending}>
          <button onClick={() => ask.mutate("explain")}>Explain Error</button>
          <button onClick={() => ask.mutate("review")}>Code Review</button>
          <h3>Socratic hints</h3>
          {([1, 2, 3] as const).map((n) => (
            <button key={n} onClick={() => ask.mutate(n)}>
              Tier {n}
            </button>
          ))}
        </fieldset>
        <div role="status">
          {ask.isPending ? "Thinking…" : ask.error?.message}
          {ask.data && (
            <>
              <b>
                {ask.data.provider === "fallback"
                  ? "Offline Fallback"
                  : "Ollama · " + ask.data.model}
              </b>
              <pre>{ask.data.answer}</pre>
            </>
          )}
        </div>
      </div>
    </aside>
  );
}
