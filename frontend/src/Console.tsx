import { lazy, Suspense, useState } from "react";
import { TerminalSquare } from "lucide-react";
import type { RunResult, Grade } from "../../shared/api-types";
const Shell = lazy(() => import("./Shell"));
type Tab = "output" | "shell" | "stdin";
export function Console({
  terminal,
  panel,
  stdin,
  input,
  code,
  language,
  result,
  pending,
  error,
}: {
  terminal: Tab;
  panel: (tab: Tab) => void;
  stdin: string;
  input: (value: string) => void;
  code: boolean;
  language: string;
  result?: RunResult | Grade;
  pending: boolean;
  error: Error | null;
}) {
  const [connected, connect] = useState(false);
  return (
    <section className="bottom column">
      <div className="bar">
        <button
          aria-pressed={terminal === "output"}
          onClick={() => panel("output")}
        >
          <TerminalSquare /> Run Output
        </button>
        <button
          aria-pressed={terminal === "stdin"}
          onClick={() => panel("stdin")}
        >
          stdin
        </button>
        {code && (
          <button
            aria-pressed={terminal === "shell"}
            onClick={() => panel("shell")}
          >
            Terminal
          </button>
        )}
        <span className="fill" />
        {result && "stage" in result && (
          <small>
            {result.stage} / {result.duration_ms} ms
          </small>
        )}
      </div>
      {terminal === "stdin" ? (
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
            "Running…"
          ) : error ? (
            error.message
          ) : result ? (
            <>
              {"passed" in result ? (
                <>
                  <b className={result.passed ? "ok" : "bad"}>
                    {result.passed ? "Passed" : "Failed"} ·{" "}
                    {result.passed_tests}/{result.total_tests} tests
                  </b>
                  <pre>{result.feedback}</pre>
                </>
              ) : (
                <>
                  <pre>{result.stdout}</pre>
                  <pre className="bad">{result.stderr}</pre>
                  <small>
                    {result.timed_out
                      ? "Timed out"
                      : result.signal
                        ? "Signal " + result.signal
                        : "Exit " + (result.exit_code ?? "—")}{" "}
                    {result.truncated && "· Truncated"}
                  </small>
                </>
              )}
              {result.diagnostics.map((d, i) => (
                <p key={i}>
                  {d.line}:{d.col} {d.message}
                </p>
              ))}
            </>
          ) : (
            <small>
              Ready · {language} {code && " / Ctrl + Enter to run"}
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
