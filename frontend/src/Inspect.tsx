import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import type {
  DebugRequest,
  DebugResult,
  XrayRequest,
} from "../../shared/api-types";
import { api } from "./api";
import type { Draft } from "./Editor";
export function useXray(
  active: boolean,
  { language, source }: Draft,
  opt_level: XrayRequest["opt_level"],
) {
  return useQuery({
    enabled: active,
    gcTime: 0,
    queryKey: ["xray", language, source, opt_level],
    queryFn: async ({ signal }) => {
      await new Promise((resolve) => setTimeout(resolve, 300));
      signal.throwIfAborted();
      return api(
        "POST /api/xray",
        { source, language: language as XrayRequest["language"], opt_level },
        signal,
      );
    },
  });
}
const flags = {
  CF: 0,
  PF: 2,
  AF: 4,
  ZF: 6,
  SF: 7,
  TF: 8,
  IF: 9,
  DF: 10,
  OF: 11,
};
export function Stepper({
  source,
  language,
  stdin,
}: {
  source: string;
  language: DebugRequest["language"];
  stdin: string;
}) {
  const [index, seek] = useState(0),
    [steps, request] = useState(0);
  const { data, error, isFetching } = useQuery<DebugResult>({
    queryKey: ["debug", language, source, steps, stdin],
    gcTime: 0,
    placeholderData: (previous) => previous,
    queryFn: async ({ signal }) => {
      if (!steps) await new Promise((resolve) => setTimeout(resolve, 400));
      signal.throwIfAborted();
      return api(
        "POST /api/debug/step",
        { language, source, steps, stdin },
        signal,
      );
    },
  });
  const max = (data?.snapshots.length ?? 0) - 1;
  const current = Math.max(0, Math.min(index, max)),
    frame = data?.snapshots[current],
    bits = BigInt(frame?.registers.eflags ?? 0);
  return (
    <section className="inspect scroll">
      <div className="bar">
        <strong>CPU Stepper</strong>
        {isFetching ? "Tracing…" : data?.stop}
        <button disabled={!current} onClick={() => seek(current - 1)}>
          Prev
        </button>
        <button
          disabled={
            isFetching ||
            max < 0 ||
            (current === max && (data?.stop !== "limit" || steps === 256))
          }
          onClick={() => {
            if (current === max) request(Math.min(256, steps + 8));
            seek(current + 1);
          }}
        >
          Next
        </button>
      </div>
      {error?.message}
      {data?.diagnostics.map((d, i) => (
        <p key={i}>{d.message}</p>
      ))}
      {frame && (
        <div className="pad">
          <input
            aria-label="CPU step"
            style={{ width: "100%" }}
            type="range"
            min={0}
            max={max}
            value={current}
            onChange={(e) => seek(+e.target.value)}
          />
          <pre>
            #{frame.step} · Line {frame.line ?? "—"}
            {"\n"}
            {frame.instruction}
          </pre>
          <h3>Registers</h3>
          <div className="registers">
            {Object.entries(frame.registers).map(([key, value]) => (
              <code key={key}>
                <b>{key.toUpperCase()}</b> {value ?? "—"}
              </code>
            ))}
          </div>
          <h3>EFLAGS</h3>
          {Object.entries(flags).map(([name, bit]) => (
            <code key={name}>
              {name}{" "}
              {frame.registers.eflags
                ? String((bits >> BigInt(bit)) & 1n)
                : "—"}{" "}
            </code>
          ))}
          <h3>Stack memory</h3>
          {frame.stack.map((w) => (
            <pre key={w.address}>
              {w.address}　{w.value ?? "—"}
            </pre>
          ))}
        </div>
      )}
    </section>
  );
}
