import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { api } from "./api";
import type { Language, MemoryTraceResult } from "../../shared/api-types";

export function MemoryTracePanel({
  language,
  source,
  stdin,
}: {
  language: Language;
  source: string;
  stdin: string;
}) {
  const [stepIdx, setStepIdx] = useState(0);
  const supported = ["python", "rust", "c", "cpp"].includes(language);

  const traceMut = useMutation({
    mutationFn: () =>
      api("POST /api/memory/trace", { language, source, stdin }),
    onSuccess: () => setStepIdx(0),
  });

  const data: MemoryTraceResult | undefined = traceMut.data;
  const steps = data?.steps ?? [];
  const cur = steps[Math.min(stepIdx, Math.max(0, steps.length - 1))];

  if (!supported) {
    return (
      <div className="mem-empty">
        <small className="muted-copy mono">
          Visual Stack/Heap/Ownership stepper supports Python, Rust, C, and C++.
        </small>
      </div>
    );
  }

  return (
    <div className="mem-root">
      <div className="row gap-sm mem-bar">
        <button
          type="button"
          className="primary micro"
          disabled={traceMut.isPending}
          onClick={() => traceMut.mutate()}
        >
          {traceMut.isPending ? "Tracing…" : "Trace Memory"}
        </button>
        {steps.length > 0 && (
          <>
            <button
              type="button"
              className="ghost micro"
              disabled={stepIdx <= 0}
              onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
            >
              Prev
            </button>
            <span className="mono gold-text">
              STEP {stepIdx + 1}/{steps.length} · L{cur?.line}
            </span>
            <button
              type="button"
              className="ghost micro"
              disabled={stepIdx >= steps.length - 1}
              onClick={() => setStepIdx((i) => Math.min(steps.length - 1, i + 1))}
            >
              Next
            </button>
            <input
              type="range"
              className="mem-scrub fill"
              min={0}
              max={Math.max(0, steps.length - 1)}
              value={Math.min(stepIdx, Math.max(0, steps.length - 1))}
              onChange={(e) => setStepIdx(Number(e.target.value))}
              aria-label="Step through memory timeline"
            />
          </>
        )}
      </div>

      {traceMut.error && <p className="bad mono">{traceMut.error.message}</p>}

      {!data && !traceMut.isPending && (
        <p className="muted-copy mem-hint">
          Click <strong>Trace Memory</strong> to step line-by-line through{" "}
          {language === "python"
            ? "Python sticky-note bindings, heap object IDs & mutable aliases"
            : language === "rust"
              ? "Rust ownership transfers, &T / &mut T borrows & Drop points"
              : "C/C++ stack frames, registers & heap allocations"}.
        </p>
      )}

      {cur && (
        <div className="mem-stage">
          <div className="mem-code-line mono">
            <span className="gold-text">L{cur.line}</span>
            <span>{cur.code}</span>
          </div>
          {cur.note && <div className="mem-note">{cur.note}</div>}

          <div className="mem-cols">
            <div className="mem-col">
              <div className="mem-col-head">
                {language === "python"
                  ? "NAMES (STICKY NOTES)"
                  : language === "rust"
                    ? "STACK / BORROWS"
                    : "STACK FRAME / REGS"}
              </div>
              {!cur.stack.length && (
                <small className="muted-copy">No bindings yet.</small>
              )}
              {cur.stack.map((b, i) => (
                <div
                  key={`${b.name}-${i}`}
                  className={"mem-row kind-" + b.mut_kind}
                >
                  <span className="mono mem-name">{b.name}</span>
                  <span className="mem-kind mono">
                    {b.mut_kind === "moved"
                      ? "MOVED"
                      : b.mut_kind === "mut_ref"
                        ? "&mut"
                        : b.mut_kind === "shared_ref"
                          ? "&ref"
                          : b.type_name}
                  </span>
                  <span className="mono mem-val fill">{b.value}</span>
                  <span className="mono muted-copy">{b.addr}</span>
                </div>
              ))}
            </div>

            <div className="mem-col">
              <div className="mem-col-head">
                {language === "c" ? "RAW STACK SLOTS" : "HEAP OBJECTS"}
              </div>
              {!cur.heap.length && (
                <small className="muted-copy">No heap allocations at this step.</small>
              )}
              {cur.heap.map((h, i) => (
                <div key={`${h.addr}-${i}`} className="mem-row kind-heap">
                  <span className="mono gold-text">{h.addr}</span>
                  <span className="mono mem-kind">{h.label}</span>
                  <span className="mono mem-val fill">{h.value}</span>
                  {h.refs > 1 && (
                    <span className="mono accent-text">{h.refs}× ALIAS</span>
                  )}
                </div>
              ))}
            </div>
          </div>

          {data?.stderr && (
            <pre className="inline-stderr" style={{ marginTop: 8 }}>
              {data.stderr}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
