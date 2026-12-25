import { lazy, Suspense, useState } from "react";
import type { RunResult, Grade, Language } from "../../shared/api-types";
import { MemoryTracePanel } from "./MemoryTrace";

const Shell = lazy(() => import("./Shell"));
export type ConsoleTab = "output" | "memory" | "shell" | "stdin";

export function Console({
  terminal,
  panel,
  stdin,
  input,
  code,
  language,
  langId,
  source,
  result,
  pending,
  error,
}: {
  terminal: ConsoleTab;
  panel: (tab: ConsoleTab) => void;
  stdin: string;
  input: (value: string) => void;
  code: boolean;
  language: string;
  langId: Language;
  source: string;
  result?: RunResult | Grade;
  pending: boolean;
  error: Error | null;
}) {
  const [connected, connect] = useState(false);
  return (
    <section className="bottom column">
      <div className="bar">
        <button
          className="tab-word"
          aria-pressed={terminal === "output"}
          onClick={() => panel("output")}
        >
          OUTPUT
        </button>
        <button
          className="tab-word"
          aria-pressed={terminal === "memory"}
          onClick={() => panel("memory")}
          title="Visual Stack, Heap & Ownership Memory Stepper"
        >
          MEMORY
        </button>
        <button
          className="tab-word"
          aria-pressed={terminal === "stdin"}
          onClick={() => panel("stdin")}
        >
          STDIN
        </button>
        {code && (
          <button
            className="tab-word"
            aria-pressed={terminal === "shell"}
            onClick={() => panel("shell")}
          >
            SHELL
          </button>
        )}
        <span className="fill" />
        {result && "stage" in result && (
          <small className="mono">
            {result.strict ? "STRICT · " : ""}
            {result.stage.toUpperCase()} / {result.duration_ms}ms
          </small>
        )}
      </div>
      {terminal === "memory" ? (
        <div className="scroll pad">
          <MemoryTracePanel language={langId} source={source} stdin={stdin} />
        </div>
      ) : terminal === "stdin" ? (
        <textarea
          className="grow"
          placeholder="Standard input for Run"
          value={stdin}
          onChange={(e) => input(e.target.value)}
        />
      ) : terminal === "shell" && code ? (
        !connected ? (
          <div className="pad">
            Host shell · Full user privileges{" "}
            <button onClick={() => connect(true)}>Connect shell</button>
          </div>
        ) : (
          <button onClick={() => connect(false)}>Disconnect</button>
        )
      ) : (
        <div role="status" className="scroll pad">
          {pending ? (
            "Executing…"
          ) : error ? (
            error.message
          ) : result ? (
            <>
              {"passed" in result ? (
                <>
                  <b className={result.passed ? "ok" : "bad"}>
                    {result.passed ? "PASSED" : "FAILED"} ·{" "}
                    {result.passed_tests}/{result.total_tests} TESTS
                  </b>
                  <pre>{result.feedback}</pre>
                </>
              ) : (
                <>
                  <pre>{result.stdout}</pre>
                  <pre className="bad">{result.stderr}</pre>
                  <small className="mono">
                    {result.timed_out
                      ? "TIMED OUT"
                      : result.signal
                        ? "SIGNAL " + result.signal
                        : "EXIT " + (result.exit_code ?? "—")}{" "}
                    {result.truncated && "· TRUNCATED"}
                  </small>
                </>
              )}
              {result.diagnostics.map((d, i) => (
                <p key={i} className="mono">
                  {d.line}:{d.col} {d.message}
                </p>
              ))}
            </>
          ) : (
            <small className="mono">
              READY · {language.toUpperCase()} {code && " · CTRL+ENTER TO RUN"}
            </small>
          )}
        </div>
      )}
      {connected && code && (
        <div className="grow column" hidden={terminal !== "shell"}>
          <Suspense fallback="Connecting…">
            <Shell />
          </Suspense>
        </div>
      )}
    </section>
  );
}
