import { useEffect, useMemo, useState } from "react";
import CodeMirror from "@uiw/react-codemirror";
import { EditorView, Decoration } from "@codemirror/view";
import { setDiagnostics, lintGutter } from "@codemirror/lint";
import { StreamLanguage } from "@codemirror/language";
import { gas } from "@codemirror/legacy-modes/mode/gas";
import { cpp } from "@codemirror/lang-cpp";
import { rust } from "@codemirror/lang-rust";
import { python } from "@codemirror/lang-python";
import { javascript } from "@codemirror/lang-javascript";
import type { Diagnostic, Language } from "../../shared/api-types";
const syntax = {
  c: cpp(),
  cpp: cpp(),
  rust: rust(),
  python: python(),
  javascript: javascript(),
  asm_x86_64: StreamLanguage.define(gas),
};
export type Draft = {
  source: string;
  language: Language;
  edit: (text: string) => void;
  diagnostics?: Diagnostic[];
  stderr?: string;
};
export function Editor({
  source,
  language,
  edit,
  diagnostics,
  line,
  hover,
  locked,
}: Draft & {
  line?: number | null;
  hover?: (line: number | null) => void;
  locked?: boolean;
}) {
  const [view, ready] = useState<EditorView>();
  const extensions = useMemo(
    () => [
      syntax[language],
      lintGutter(),
      EditorView.domEventHandlers({
        mousemove(event, v) {
          const pos = v.posAtCoords(event);
          hover?.(pos == null ? null : v.state.doc.lineAt(pos).number);
        },
        mouseleave() {
          hover?.(null);
        },
      }),
      EditorView.decorations.compute(["doc"], (state) =>
        line && line <= state.doc.lines
          ? Decoration.set([
              Decoration.line({ class: "linked" }).range(
                state.doc.line(line).from,
              ),
            ])
          : Decoration.none,
      ),
    ],
    [language, line, hover],
  );
  useEffect(() => {
    if (!view) return;
    const doc = view.state.doc;
    view.dispatch(
      setDiagnostics(
        view.state,
        (diagnostics ?? []).flatMap((d) => {
          if (!d.line || d.line < 1 || d.line > doc.lines) return [];
          const row = doc.line(d.line),
            chars = Array.from(row.text);
          const index = Math.max(0, (d.col ?? 1) - 1);
          const from = row.from + chars.slice(0, index).join("").length;
          return [
            {
              from,
              to: d.col ? from + (chars[index]?.length ?? 0) : row.to,
              severity: d.severity === "note" ? "info" : d.severity,
              message: d.message,
            },
          ];
        }),
      ),
    );
  }, [view, diagnostics, source]);
  return (
    <CodeMirror
      className="editor"
      value={source}
      onCreateEditor={ready}
      onChange={edit}
      extensions={extensions}
      readOnly={locked}
      height="100%"
      theme="dark"
    />
  );
}
